"""Localized P06.5 mesh repairs. Only invoked on the frozen P06 scene."""
import bpy, bmesh, math
from mathutils import Vector as V
from common.building_kit import BuildingBM
from common.materials import get_material, MATERIAL_SPECS
from common.arch_primitives import add_open_arch_wall
from buildings.zone_c_dorms import _wing_anti_z_params
B=bpy.data
W='wall_white_gray'
C='wall_cream'
Y='wall_dorm_yellow'
R='roof_red_tile'
S='roof_slate_blue'
K='metal_dark_gray'
T='terracotta_pillar'
J='wall_red_brick'
G='glass_arch_dark'
L='P06_Low_E'
BL='stand_blue'
A='accent_orange'
P='concrete_plaza'
MET='metal_stainless'
def components(o,fn):
    """Operate on intact primitives so faces of adjoining wings are never sliced."""
    assert o.data.users==1
    m=bmesh.new()
    m.from_mesh(o.data)
    kill=[]
    for seed in m.verts:
        if seed.tag:continue
        seed.tag=True
        group=[seed]
        for v in group:
            for e in v.link_edges:
                q=e.other_vert(v)
                if not q.tag:q.tag=True;group.append(q)
        if not seed.link_faces:continue
        key=o.data.materials[seed.link_faces[0].material_index].name
        xs,ys,zs=zip(*(v.co[:] for v in group))
        lo=V((min(xs),min(ys),min(zs)))
        hi=V((max(xs),max(ys),max(zs)))
        if fn(key,(lo+hi)*.5,hi-lo,lo,hi,group):kill.extend(group)
    if kill:bmesh.ops.delete(m,geom=kill,context='VERTS')
    m.to_mesh(o.data); m.free();o.data.update()
    return len(kill)

def getmat(k):
    name=MATERIAL_SPECS[k][0] if k in MATERIAL_SPECS else k
    m=B.materials[name]
    assert get_material(k,fake_user=m.use_fake_user)==m
    return m
def finish(bb,root):
    name='P065_'+root.name
    assert B.objects.get(name) is None
    m=B.meshes.new(name)
    bmesh.ops.recalc_face_normals(bb.bm,faces=list(bb.bm.faces))
    bb.bm.to_mesh(m);bb.bm.free()
    for k in bb.mat_keys:m.materials.append(getmat(k))
    m.update()
    assert not m.validate(verbose=True),name
    o=B.objects.new(name,m);root.users_collection[0].objects.link(o);o.parent=root
    return o
def poly(b,pts,key):
    b._make_face([b._new_vert(v) for v in pts],b.mat_idx(key))
def pane(b,x,y,z,w,h,key=G,side=-1):
    # The outside sheet is a real second surface with air space.
    b.box((w,.042,h),(x,y,z),key)
    b.box((w-.018,.009,h-.018),(x,y+side*.105,z),L)
    for u in (-.5,.5,0):b.box((.058,.137,h+.066),(x+u*w,y+side*.073,z),K)
    for v in (-.5,.5,.23):b.box((w,.14,.055),(x,y+side*.073,z+v*h),K)
def archpane(b,x,y,z,w,h,trim=W):
    with b.wing(x,y,0,z):
        rise=min(w*.5,h*.32)
        k=h-rise
        def top(a):return (.5*w*math.cos(a),k+rise*math.sin(a))
        curve=[top(math.pi*j/24) for j in range(25)]
        for offset,key in [(-.04,G),(-.143,L)]:
            poly(b,[(u,offset,v) for u,v in [(-w/2,0),(w/2,0),*curve]],key)
        for (u,v),(p,q) in zip(curve,curve[1:]):
            b.box((math.hypot(u-p,v-q)+.02,.245,.155),((u+p)/2,-.107,(v+q)/2),trim,rot_y_deg=math.degrees(math.atan2(q-v,u-p)))
        for i in (-.5,.5):b.box((.165,.256,k),(i*w,-.11,k/2),trim)
        for i in range(-2,3):
            hh=k+rise*math.sqrt(1-(i/3)**2)
            b.box((.054,.145,hh),(i*w/6,-.124,hh/2),K)
        for h1 in (k,k*.45):b.box((w,.148,.063),(0,-.12,h1),K)
def gable(b,w,d,z,r,tile,wall,over=.5):
    # Ridge along X. Solid end walls sit inside the projecting tile edges.
    h=d/2
    a=math.degrees(math.atan2(r,h))
    b.box((w+.22,d+.25,.18),(0,0,z+.09),W)
    for sy in (-1,1):
        length=(h+over)/math.cos(math.radians(a))
        y=sy*(h+over)*.5
        zz=z+.21+r*(1-abs(y)/h)
        b.box((w+2*over,length+.04,.13),(0,y,zz),tile,rot_x_deg=-sy*a)
        for side in (-1,1):
            b.box((over+.08,length,.135),(side*(w+over)/2,y,zz-.129),W,rot_x_deg=-sy*a)
        b.box((w+2*over,.105,.12),(0,sy*(h+over),z+.126-r*over/h),W)
    for sx in (-1,1):
        pts=[(sx*w/2,y,q) for y,q in [(-h,z+.09),(h,z+.09),(0,z+r+.2)]]
        poly(b,pts if sx==1 else pts[::-1],wall)
    b.box((w+2*over+.06,.21,.17),(0,0,z+.28+r),tile)

def teaching(root,spec,key):
    b=BuildingBM()
    if key=='A01':
        # East end of the large northern wing, s_3623720.
        with b.wing(47,4,90):
            b.box((5.4,.22,14.65),(5,-.09,7.4),'accent_blue_gray')
            for x in (2.38,7.62):b.box((.39,.34,14.8),(x,-.18,7.4),A)
            for j in range(4):
                z=3.7*j
                pane(b,-2.1,-.064,z+1.75,4.2,2.7)
                b.box((8.2,1.75,.22),(-2.1,-.84,z+.12),W)
                if j:
                    b.box((8.15,.085,.078),(-2.1,-1.69,z+1.28),BL)
                    for i in range(36):b.box((.044,.047,1.05),(-6.13+i*.23,-1.69,z+.75),BL)
                for x in (-6.08,1.86):b.box((.26,.25,3.7),(x,-1.52,z+1.85),W)
            b.box((8.6,2.02,.25),(-2.1,-.93,14.75),W)
        label(root,'启智楼',(47.24,9,8.2),-1,1.55,'gold_plaque')
        return finish(b,root)
    y=spec['wings'][0]['depth']/2
    # Air views show the paired dormers on the north pitch as well.
    for sign in (-1,1):
        with b.wing(sign*10.8,y-.99,90):
            b.box((2.7,4.25,1.1),(0,0,19.44),W)
            gable(b,2.67,4.3,19.91,.92,S,W,.16)
            b.box((.084,3.28,.32),(1.37,0,19.9),K)
            for i in range(-6,7):b.box((.07,.04,.35),(1.415,i*.25,19.9),W)
    if key in ('A04','A05','A06'):
        flip=1 if key=='A04' else -1
        def remove(k,c,d,l,h,g):
            if -10.1<c.y<-7.25 and abs(c.x-flip*4.48)<.03 and 4.4<c.z<5.32 and d.y>2.5:return True
            if -11.5<c.y<-6.85 and abs(c.x)<4.72 and l.z>6.7 and h.z<7.94 and k in ('MAT_Stand_Blue','MAT_Metal_Stainless'):
                if key=='A06':return True
                if d.x>8.5 and d.y>4:return True
        components(root,remove)
        if key!='A06':
            for dz in (-.005,.074):
                b.box((8.84,4.35,.008),(0,-9.175,7.35+dz),L,rot_x_deg=-10)
        # Open the landing's return rail. Reinforced concrete dog-leg stringers.
        with b.wing(flip*4.6,-8.6,180 if flip==1 else 0):
            run,rise,n=7.04,4.21,24
            for j in range(n):
                x=(j+.5)*run/n;z=rise-j*rise/n
                b.box((run/n+.01,2.15,.225),(-x,0,z-.1125),P)
                b.box((.053,2.14,.027),(-x-run/n*.42,0,z+.006),K)
            ang=-math.degrees(math.atan2(rise,run))
            for sy in (-1,1):
                b.box((math.hypot(run,rise),.22,.31),(-run/2,sy*.945,rise/2-.16),A,rot_y_deg=ang)
                for off in (.19,1.09):
                    b.box((math.hypot(run,rise),.08,.078),(-run/2,sy,off+rise/2),BL,rot_y_deg=ang)
                for j in range(n+1):
                    b.box((.055,.057,1.14),(-j*run/n,sy,rise*(1-j/n)+.54),BL)
            b.box((1.45,2.23,.64),(-run-.7,0,-.255),'stone_ashlar_gray')
            b.box((.18,2.18,.28),(0,0,rise-.14),W)
    return finish(b,root)
def label(root,txt,loc,sgn,size,material):
    name='P065_Letters_'+root.name
    c=B.curves.new(name,'FONT'); c.font=B.fonts['KaiTi Regular']
    c.body='\n'.join(txt);c.align_x='CENTER';c.align_y='CENTER'
    c.size=size;c.space_line=1.39;c.extrude=.033;c.bevel_depth=.009
    obj=B.objects.new(name,c);root.users_collection[0].objects.link(obj)
    obj.parent=root;obj.location=loc;obj.rotation_euler=(math.pi/2,0,-sgn*math.pi/2)
    c.materials.append(getmat(material))

def gym(root,spec,key):
    b=BuildingBM()
    # Set the vaulted metal skin and all its standing seams back from the gables.
    for o in [root,B.objects['P06_Trim_'+root.name]]:
        def lift(k,c,d,l,h,group):
            if l.z>14.09 and (k in ('MAT_Roof_MetalLightBlue','MAT_Metal_Stainless') or h.z>14.48):
                for v in group:
                    v.co.x*=.925
                    v.co.z+=1.68
        components(o,lift)
    b.box((70.45,37.66,1.85),(0,0,15.04),W)
    b.box((70.7,40.35,.68),(0,0,15.84),'accent_blue_gray')
    for sign in (-1,1):
        with b.wing(0,0,90-90*sign):
            b.box((70.3,.55,.16),(0,-18.94,14.21),W)
            for j in (-4,-3,-2,-1,1,2,3,4):
                pane(b,7.62*j,-18.93,14.9,4.5,.82,'glass_semi_refl')
                b.box((.35,.42,1.4),(7.62*j-math.copysign(3.57,j),-18.85,14.85),W)
            for j in range(-5,6):b.box((.18,.44,1.09),(j*.54,-19,14.97),'accent_blue_gray')
            b.box((6.3,.5,.18),(0,-19.14,15.46),W)
            b.box((6.3,.5,.18),(0,-19.14,14.44),W)
            b.box((2.15,38.7,.22),(36.18,0,14.16),'roof_metal_lightblue')
            b.box((.21,37.66,1.67),(35.05,0,15.05),W)
            b.box((70.78,.18,.79),(0,-20.22,16.04),'accent_blue_gray')
    return finish(b,root)

def dorm(root,spec,key):
    b=BuildingBM()
    h=spec['floors']*spec['floor_height']
    wings=spec.get('wings') or [dict(width=spec['width'],depth=spec['depth'],dx=0,dy=0,rotation_z=0)]
    ew=0
    roofs=[]
    for i,w in enumerate(wings):
        a,d,dz,*_=_wing_anti_z_params(i,w,ew)
        if a>=d and abs(w['rotation_z'])<=1:ew+=1
        if key=='C09' and i==1:continue
        if a<24 and d<24:continue
        roofs.append((w['dx'],w['dy'],a,d,h+dz,w['rotation_z']))
    def replace(k,c,dim,lo,hi,verts):
        if key=='C09':
            if lo.x>-3.99 and hi.x<13.99 and lo.y>-15.59 and hi.y<10.96 and hi.z>.29:
                return True
        if k not in ('MAT_Roof_RedTile','MAT_Wall_WhiteGray') or hi.z<h-.14:return
        for x,y,w,d,z,r in roofs:
            if abs(c.x-x)<.04 and abs(c.y-y)<.04 and lo.z>z-.01 and (k=='MAT_Roof_RedTile' or max(dim.x,dim.y)>20):
                return True
    removed=components(root,replace)
    assert removed>=len(roofs)*14,(key,removed)
    for x,y,w,d,z,r in roofs:
        depth=min(w,d)
        with b.wing(x,y,r+(90 if d>w else 0)):
            gable(b,max(w,d),depth,z,min(3.4,max(2.1,depth*.165)),R,Y)
            for sign in (-1,1):b.box((.07,.57,.55),(sign*(max(w,d)*.5+.016),0,z+1.0),K)
    if key=='C09':
        with b.wing(5,-12.5):
            # Two-level entrance between the residential bars. Existing stairs and sign stay.
            for side in (-1,1):
                b.box((1.5,5.42,3.68),(side*5.15,0,1.84),Y)
                b.box((1.53,5.48,.92),(side*5.15,0,.46),'stone_base_gray')
            b.box((11.8,5.4,2.6),(0,0,4.90),Y)
            b.box((9.13,5.32,.24),(0,0,3.51),W)
            b.box((8.85,.2,3.36),(0,2.38,1.86),'window_dark_recess')
            for x in (-2.87,2.87):pane(b,x,2.19,1.78,2.48,2.92)
            with b.wing(0,0,90):gable(b,5.43,11.8,6.2,2.49,R,Y,.29)
            for y,mat in [(-2.77,G),(-2.868,L)]:
                poly(b,[(x,y,z) for x,z in [(-2.63,5.24),(2.63,5.24),(2.63,7.12),(0,8.21),(-2.63,7.12)]],mat)
            for x in (-2.63,-1.315,0,1.315,2.63):
                hh=3-.415*abs(x)
                b.box((.068,.16,hh),(x,-2.846,5.22+.5*hh),W)
            for z in (5.24,6.30,7.13):b.box((5.34,.16,.075),(0,-2.85,z),W)
            for sx in (-1,1):
                b.box((2.87,.16,.08),(sx*1.32,-2.85,7.67),W,rot_y_deg=sx*22.55)
        b.box((15.92,19.88,3.53),(5,0,1.775),Y)
        b.box((16.02,19.95,.22),(5,0,3.62),W)
        for sx in (-1,1):
            b.box((1.79,.18,1.06),(5+sx*7,-9.89,4.17),Y)
    return finish(b,root)

def canteen(root,spec,key):
    b=BuildingBM()
    # Tall glazing on both sides of the raised longitudinal roof monitor.
    def adjust(k,c,d,l,h,vs):
        if l.z>=12.21 and 5.3<=c.x<=11.1 and abs(c.y)<14:return True
        if l.z>=12.21 and c.x>13.9 and abs(abs(c.y)-24.5)<5.6 and h.z>12.6 and d.y<12:
            for v in vs:v.co.x-=38.4;v.co.y+=math.copysign(11,c.y)
    components(root,adjust)
    for i in range(-8,9):
        with b.wing(0,i*4.25):
            for side in (-1,1):
                with b.wing(1.94*side,0,90*side):
                    pane(b,0,0,13.02,4.17,1.36)
                    b.box((.16,.3,1.65),(2.1,0,13.02),W)
    b.box((4.8,72.8,.23),(0,0,13.87),P)
    for side in (-1,1):
        b.box((.32,72.8,.15),(side*2.33,0,14.05),R)
        b.box((4.3,.4,1.81),(0,side*36,13.03),W)
    for j in range(-3,4):
        b.box((1.12,2.1,.72),(0,j*10.2,14.22),K)
        b.box((1.48,2.4,.1),(0,j*10.2,14.63),MET)
    return finish(b,root)
def college(root,spec,key):
    b=BuildingBM()
    # Break the east bar at the existing gallery, shorten its full-height ends.
    def split(k,c,d,l,h,vs):
        if l.x>13.65 and h.x<31.39 and l.y>-27 and h.y<35 and h.z>0.25:
            if abs(c.x-22.5)<8.72:
                if d.y>49 or abs(c.y-4)<4.2 or k=='MAT_Roof_RedTile':return True
        if k=='MAT_Roof_RedTile' and h.z>10:return True
    components(root,split)
    for i,w in enumerate(spec['wings']):
        x,y=w['dx'],w['dy']
        a,d,dz,*_=_wing_anti_z_params(i,w,int(i==4))
        long=max(a,d);short=min(a,d);z=10.2+dz
        with b.wing(x,y,90 if d>a else 0):
            if i==2:
                for sign in (-1,1):
                    with b.wing(sign*17.1,0):
                        b.box((25.68,15.86,z),(0,0,z/2),C)
                        for zz in (3.4,6.8,z):b.box((25.95,16.13,.19),(0,0,zz),W)
                        for row in range(3):
                            for pos in [-10,-6,-2,2,6,10]:
                                pane(b,pos,-7.99,1.98+row*3.35,2.62,1.96,'glass_semi_refl')
                        b.hip_roof(25.74,short,z+.08,2.56,.51,R,R)
                        with b.wing(-sign*6.5,-.48):
                            b.box((9.7,16.8,.62),(0,0,z+.28),C)
                            b.hip_roof(9.85,16.85,z+.55,2.09,.46,R,R)
                for zz in (3.4,6.8):
                    b.box((8.68,3.15,.26),(0,-6.18,zz),W)
                    for sy in (-1,1):
                        b.box((8.68,.11,.91),(0,-6.18+sy*1.49,zz+.56),C)
            else:
                b.hip_roof(long,short,z+.025,2.32,.51,R,R)
                for sign in (-1,1):
                    with b.wing(sign*(long*.5-6.15),0):
                        b.box((11.71,short+.24,.42),(0,0,z+.19),C)
                        b.hip_roof(11.71,short+.19,z+.38,2.34,.53,R,R)
    return finish(b,root)

def rail(b,x,y,z,w):
    b.box((w,.09,.08),(x,y,z+1.04),K)
    b.box((w,.065,.06),(x,y,z+.17),K)
    n=math.ceil(w/.225)
    for j in range(n+1):b.box((.045,.045,1.05),(x+w*(j/n-.5),y,z+.522),K)

def tower(b):
    # Walkable, faceted loggias on the lower levels and glazing only on the upper tier.
    for i in range(8):
        with b.wing(0,0,i*45):
            b.box((.37,.39,17.87),(1.25,-3.025,13.375),W)
            if i in (0,1,7,2,6):
                for z in (4.53,8.19,11.85,15.51):
                    b.box((2.52,.38,.53),(0,-2.99,z+.18),T)
                    if z<15:rail(b,0,-3.006,z+.41,2.29)
                archpane(b,0,-3.03,15.95,2.16,3.35,C)
                b.box((2.48,.33,1.09),(0,-3.021,19.88),C)
    def ring(z,r):
        return [b._new_vert((r*math.cos((j+.5)*math.pi/4),r*math.sin((j+.5)*math.pi/4),z)) for j in range(8)]
    for z,r,depth in [(4.49,3.29,.16),(8.19,3.28,.21),(11.85,3.28,.21),(15.51,3.28,.23),(19.38,3.26,.18),(22.18,4.07,.24)]:
        p,q=ring(z-depth,r),ring(z,r)
        b._make_face(p[::-1],b.mat_idx(W));b._make_face(q,b.mat_idx(W))
        for j in range(8):b._make_face([p[j-1],p[j],q[j],q[j-1]],b.mat_idx(W))
    p=ring(22.18,4.14)
    tip=b._new_vert((0,0,23.86))
    for j in range(8):b._make_face([p[j-1],p[j],tip],b.mat_idx('roof_crimson_tile'))

def west(root,spec,key):
    b=BuildingBM()
    def obsolete(k,c,d,l,h,g):
        if abs(c.x+33.22)<.08 and 33.25<c.y<37.29 and 4.45<l.z<4.48:return True
        if abs(c.x+33.22)<.08 and d.y>90 and c.z>5:return True
        if -36<c.x<-26 and -6<c.y<4 and h.z>6 and l.z>=4.21:return True
        if abs(c.x+15.5)<.05 and abs(c.y-3)<.05 and d.y>81:return True
        if -12<c.x<-1.2 and abs(abs(c.y-3)-19.5)<4.7 and 4.4<l.z<9 and d.x<11 and d.y<=9.1:return True
    for obj in (root,B.objects['P06_Trim_'+root.name]):components(obj,obsolete)
    # Original terrace with a sunken rectangular lightwell in front of the hall.
    for i,(x0,x1,y0,y1) in enumerate([(-29.5,-24.5,-38,44),(-14,-1.5,-38,44),(-24.5,-14,-38,-6.65),(-24.5,-14,3.05,44)]):
        x,y=(x0+x1)/2,(y0+y1)/2
        if i:
            b.box((x1-x0,y1-y0,5.76),(x,y,1.52),'stone_ashlar_gray')
        else:
            b.box((4.85,81.94,.25),(x,y,4.22),C)
            for v in range(-38,45,6):
                b.box((.51,.48,5.65),(-25.05,v,1.31),W)
            for v in (-32,-26,-20,-14,10,16,22,28,34,40):
                b.box((4.87,.29,.38),(x,v,4.04),W)
            for v in (8.5,14.5,20.5,26.5,32.5,38.5):
                with b.wing(-24.55,v,-90):pane(b,0,.01,1.65,3.4,3.05)
            b.box((8.51,82,.15),(-28.76,3,.068),P)
        b.box((x1-x0,y1-y0,.18),(x,y,4.41),P)
    for sign in (-1,1):
        b.box((10.82,.26,.47),(-19.25,-1.8+sign*4.92,4.7),W)
        b.box((.26,9.66,.47),(-19.25+sign*5.3,-1.8,4.7),W)
    b.box((10.5,9.7,.25),(-19.25,-1.8,.15),P)
    for x,y,rot,length in [(-19.25,-6.72,0,10.6),(-19.25,3.12,0,10.6),(-24.55,-1.8,90,9.74),(-13.95,-1.8,90,9.74)]:
        with b.wing(x,y,rot):rail(b,0,0,4.82,length)
    # Landing of the exterior stair on the north side of the tower.
    for a0,a1 in [(-47,33.25),(37.29,49)]:b.box((.09,a1-a0,.08),(-33.22,(a0+a1)/2,5.4),K)
    for j in range(25):
        x=-33.37-j*.33
        z=4.48-j*4.36/24
        b.box((.34,4.05,z+.48),(x,35.27,z/2-.24),J)
        b.box((.346,4.11,.074),(x,35.27,z),W)
        for sy in (-1,1):b.box((.042,.042,1.04),(x,35.27+sy*1.98,z+.52),K)
    for sy in (-1,1):
        for offset in (.25,1.04):
            b.box((9.29,.072,.072),(-37.33,35.27+sy*1.98,2.3+offset),K,rot_y_deg=-28.83)
    # Extend existing transverse wings across the existing podium.
    for cx,cy,w,d,top,main in [(-15.54,20.75,23.5,23.72,19.97,True),(-22.35,-21,16.1,11.04,19.02,False)]:
        with b.wing(cx,cy,-90):
            b.box((w,d,top-4.48),(0,0,(top+4.48)/2),C)
            for z in (14.98,15.19,top-.11):
                b.box((w+.38,d+.39,.144),(0,0,z),T if z==14.98 else W)
            b.cornice(w,d,top,.42,.47,W)
            b.hip_roof(w,d,top+.42,2.48,.65,R,R)
            for rot,span,depth in ((0,w,d),(-90,d,w),(90,d,w)):
                with b.wing(0,0,rot):
                    count=max(3,round(span/4))
                    for j in range(count):
                        x=(j+.5-count/2)*(span-1.12)/count
                        if main and rot==0 and -4.8<x<8.5:continue
                        for f in range(4):
                            z=4.58+f*(top-4.58)/4
                            b.box((2.24,.13,1.12),(x,-depth/2-.038,z+.57),T if f!=3 else C)
                            if f==2:archpane(b,x,-depth/2-.074,z+1.07,2.16,2.41,T)
                            else:pane(b,x,-depth/2-.063,z+2.12,2.19,2.06 if f<3 else 1.84)
                    if not main:
                        for j in range(count+1):
                            b.box((.54,.4,10.72),((j-count/2)*(span-1.12)/count,-depth/2-.17,9.85),W)
    with b.wing(-28.36,22.05,-90):tower(b)
    b.box((.39,6.83,14.98),(-27.58,16.45,12.01),C)
    for z in (15.03,15.25):b.box((.51,6.87,.132),(-27.66,16.45,z),T if z<15.2 else W)
    label(root,'笃行楼',(-27.81,16.45,10.74),1,1.69,W)
    # Side returns of the court in s_3623730/f. Span to the first and last bars.
    for cy,wd,x0,depth in [(40.58,16.02,-13,5.42),(-35.77,19.93,-10.6,8.42)]:
        with b.wing(x0,cy,-90):
            b.box((wd,depth,13.55),(0,0,10.99),C)
            for j in range(4):
                u=wd*((j+.5)/4-.5)
                for level in range(3):
                    z=4.56+level*3.47
                    b.box((2.5,.12,.96),(u,-depth/2-.06,z+.51),T)
                    if level==2:archpane(b,u,-depth/2-.09,z+.91,2.4,2.57)
                    else:pane(b,u,-depth/2-.09,z+2.09,2.4,2.23)
                pane(b,u,-depth/2-.05,16.28,2.05,1.5)
            b.cornice(wd,depth,14.97,.26,.27,W)
            b.cornice(wd,depth,17.74,.35,.37,W)
            b.box((wd+.2,depth+.21,.15),(0,0,18.16),P)
            for u in (-.44*wd,.44*wd):
                b.box((.71,depth-.04,6.22),(u,0,1.47),'stone_ashlar_gray')
    # Recessed central hall with a two-tier red-tiled lantern.
    with b.wing(-5,-1.8,-90):
        b.box((23.2,8,8.78),(0,0,8.85),C)
        for x in (-10.48,-7.77,7.77,10.48):
            for z in (6.61,10.41):pane(b,x,-4.05,z,1.63,2.8)
        b.box((12.48,1.1,8.94),(0,-4.52,8.93),J)
        archpane(b,0,-5.09,4.54,8.96,6.61)
        for side in (-1,1):
            for z in (6.8,9.9):b.box((.38,.15,1.35),(side*5.46,-5.12,z),W)
        b.cornice(23.3,8,13.24,.39,.36,W)
        b.box((12.66,8.8,.42),(0,-.88,13.62),W)
        with b.wing(0,-.88):
            b.hip_roof(12.6,8.7,13.83,1.31,.45,R,R)
            b.box((8.95,6.36,1.83),(0,0,15.45),C)
            for x in (-3.44,-1.72,0,1.72,3.44):archpane(b,x,-3.2,14.95,1.23,1.33)
            b.hip_roof(9.6,6.94,16.39,1.51,.56,R,R)
    return finish(b,root)

def east(root,spec,key):
    b=BuildingBM()
    # The older short arcade terminated in midair south of the north bar.
    def short(k,c,d,l,h,g):
        return l.x>-32.4 and h.x<-25.83 and l.y>=-5.32 and h.y<23.38 and h.z<=7.67 and (c.y<19.45 or d.y>26)
    components(root,short)
    with b.wing(-29,.5,90):
        for z in (4.52,9.07):
            b.box((41.65,4.14,.29),(0,0,z),W)
            b.box((41.66,4.22,.16),(0,0,z-.22),T)
            for side in (-1,1):
                rail(b,0,side*1.92,z+.13,41.38)
        for x in (-18.9,-12.9,12.9,18.9):
            for sy in (-1.76,1.76):b.box((.6,.54,10.7),(x,sy,3.76),C)
        for sy in (-2.44,2.44):
            add_open_arch_wall(b,-6.05,6.05,-1.65,10.12,sy,.7,True,[(0,8.72,6.08)],J,C,24)
            b.box((12.47,1.05,.32),(0,sy,10.11),W)
            b.box((.57,1.06,.71),(0,sy,9.56),C)
            add_open_arch_wall(b,-5.06,5.06,10.2,13.42,sy*.78,.54,True,[(j*3.07,2.68,11.81) for j in (-1,0,1)],C,T)
        for side in (-1,1):
            b.box((1.64,4.88,11.64),(side*5.22,0,4.23),J)
            b.box((.46,3.8,3.32),(side*4.83,0,11.78),C)
        b.box((12.33,5.79,.31),(0,0,10.15),W)
        b.cornice(10.64,4.85,13.42,.42,.47,W)
        b.hip_roof(11.24,5.55,13.83,1.48,.82,R,R)
        b.box((11.36,10.2,.26),(0,0,.04),P)
        b.box((6.23,25,.26),(0,-17.6,.028),P)
        for sy in (-1,1):b.box((.22,24.99,.31),(sy*3.17,-17.6,.072),'stone_ashlar_gray')
    return finish(b,root)

# Additional occupied rectangles on existing foundation / bridge axes. Coordinates in metres.
def pads():
    return [
        ('B03',422.5,-110,28,82,3.74),('B03',407,-112,5.15,96,3.74),
        ('B04',505,-111.5,6.1,41.65,8.15),('B04',505,-111.5,10.3,11.4,8.15),('B04',521.5,-111.5,25,6.2,8.15),
        ('B03',427.4,-148.77,8.5,20,3.74),('B03',425,-72.42,5.48,16.04,3.74),
        ('B03',400.63,-77.73,8.67,4.13,3.74),
        ('D04',-107,-199,8.1,12.5,-1.5),('C02',-199.3,-148,5.2,9.1,2.29),('C09',67,53.6,15.9,10,18.66)]
def environment(groups,specs):
    import numpy as np
    from mathutils.bvhtree import BVHTree
    from common.build_terrain import apply_grading
    from buildings.env_props import SpatialMask
    mask=SpatialMask()
    ground=B.objects['Campus_Terrain_Graded']
    assert 'Env_Terrain' in [c.name for c in ground.users_collection]
    mesh=ground.data
    coords=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',coords.ravel())
    local=[p for p in pads() if p[0][0] in groups]
    cfg=[]
    for key,x,y,w,d,z in local:
        mask.rect_zones.append((x,y,w/2,d/2,1.,0.,math.hypot(w,d)/2))
        cfg.append(dict(cx=x,cy=y,width=w,depth=d,target_z=z,blend_m=2.5))
    heights=apply_grading(*coords.T,cfg)
    idx=np.where(abs(heights-coords[:,2])>.0001)[0]
    diffs=[]
    for i in idx:
        v=mesh.vertices[int(i)]
        diffs.append([int(i),round(v.co.z,6),round(float(heights[i]),6)])
        v.co.z=float(heights[i])
    mesh.update()
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    terrain=BVHTree.FromObject(ground,dg)
    def floor(x,y):
        p=terrain.ray_cast((x,y,300),(0,0,-1))[0]
        return None if p is None else p.z
    # The source point index and all attributes (species, scale and yaw) are retained.
    sites=[o for o in B.objects if o.name.startswith('GN_')]
    used=[v.co.xy.copy() for o in sites if o.name in ('GN_Copse','GN_Canopy') for v in o.data.vertices]
    moved=[]
    # Includes the full-resolution canopy above the north edge of C14.
    conflicts={'GN_Canopy':{12,2201},'GN_Copse':{370,1992,2419,4553,4019}}
    used.extend(o.matrix_world.translation.xy.copy() for o in B.collections['Env_Props'].all_objects if o.name.startswith(('Tree_','Palm_','HillTree_')))
    for o in sites:
        for v in o.data.vertices:
            x,y,z=v.co
            prior=v.index in conflicts.get(o.name,set())
            if not prior and not any(abs(x-a)<w/2+12 and abs(y-b)<d/2+12 for _,a,b,w,d,_ in local):continue
            scale=o.data.attributes['P06Scale'].data[v.index].value
            margin=4.72*scale if o.name in ('GN_Canopy','GN_Copse') else 1.2
            if not prior and not any(abs(x-a)<w/2+margin and abs(y-b)<d/2+margin for _,a,b,w,d,_ in local):continue
            assert prior or mask.hits_building(x,y,margin)
            for j in range(1,900):
                r=5+j*.084;angle=j*2.399963+v.index
                xx=x+r*math.cos(angle);yy=y+r*math.sin(angle)
                if 492<xx<549 and -135<yy<-92:continue
                if 435<xx<480 and -185<yy<-42:continue
                if not mask.is_clear_for_tree(xx,yy,margin,2.5):continue
                zz=floor(xx,yy)
                if zz is None or any(abs(t.x-xx)<4.3 and abs(t.y-yy)<4.3 for t in used):continue
                if any(abs(xx-a)<w/2+margin+1 and abs(yy-b)<d/2+margin+1 for _,a,b,w,d,_ in local):continue
                v.co=(xx,yy,zz-.11)
                used.append(v.co.xy.copy())
                moved.append([o.name,v.index,[x,y,z],list(v.co)])
                break
            else:raise RuntimeError(('No safe site',o.name,v.index))
        o.data.update()
    bpy.context.view_layer.update()
    for name in ['Tree_St_0386','Tree_St_0462','Tree_St_0463','Tree_St_0468']:
        o=B.objects[name];x,y,z=o.location
        for j in range(1300):
            r=2+j*.023
            a=j*2.399963
            xx=x+r*math.cos(a);yy=y+r*math.sin(a)
            if name=='Tree_St_0386' and yy<4.7:continue
            if not mask.is_clear_for_tree(xx,yy,5.45,1.5):continue
            if any(abs(t.x-xx)<3.7 and abs(t.y-yy)<3.7 for t in used):continue
            zz=floor(xx,yy)
            if zz is None:continue
            o.location=(xx,yy,zz-.09)
            used.append(o.location.xy.copy())
            moved.append([name,None,[x,y,z],list(o.location)])
            break
        else:raise RuntimeError(('No safe site',name))
    bpy.context.view_layer.update()
    # Perimeter contacts with masonry found by the all-building test, excluding bed substrate.
    edge_sites=[["GN_Understory",274313,-235540],["GN_Understory",273059,-235538],["GN_Understory",274745,-235474],["GN_Shrub",251972,-231265],["GN_Shrub",255651,-229733],["GN_Shrub",255100,-231365],["GN_Shrub",257583,-231452],["GN_Shrub",255961,-231404],["GN_Shrub",257415,-231476],["GN_Understory",254480,-231395],["GN_Understory",256135,-231465],["GN_Understory",253482,-231327],["GN_Understory",252179,-231287],["GN_Understory",257147,-231473],["GN_Understory",250557,-229542],["GN_Understory",254552,-229703],["GN_Understory",253791,-231338],["GN_Understory",257804,-231481],["GN_Understory",250053,-229508],["GN_Understory",257470,-231458],["GN_Understory",257617,-231511],["GN_Understory",250599,-229496],["GN_Understory",250790,-229576],["GN_Understory",253060,-229648],["GN_Understory",253211,-231335],["GN_Understory",251114,-231258],["GN_Understory",257357,-229788],["GN_Understory",255724,-231386],["GN_Understory",253685,-231347],["GN_Understory",250473,-231230],["GN_Understory",250882,-231230],["GN_Shrub",235807,-234346],["GN_Shrub",235818,-232856],["GN_Shrub",234831,-234106],["GN_Shrub",237377,-234223],["GN_Shrub",235950,-234391],["GN_Shrub",237491,-233111],["GN_Shrub",234963,-233021],["GN_Shrub",234556,-233248],["GN_Shrub",237626,-233159],["GN_Shrub",235141,-234239],["GN_Understory",235589,-234343],["GN_Understory",237602,-233222],["GN_Understory",235032,-233037],["GN_Understory",235216,-234225],["GN_Understory",237412,-234187]]
    # Full-resolution leaves reach further than the viewport proxy.
    extra={282,315,346,360,1,10,13,25,72,84,119,127,128,151,168,209,222,223,224,234,257,264,430,447,459}
    gate=B.objects['SG_Center_Planter'].matrix_world
    q=gate.inverted()
    adjusted=[]
    for name in ('GN_Understory','GN_Shrub'):
        obj=B.objects[name]
        for v in obj.data.vertices:
            if not (name=='GN_Understory' and v.index in extra) and [name,round(v.co.x*1000),round(v.co.y*1000)] not in edge_sites:continue
            old=list(v.co);p=q@v.co
            if abs(p.x)<6:
                p.y=math.copysign(1.033+.017*math.sin(v.index*2.3),p.y)
            else:
                cx=-17.5 if p.x<0 else 19.8
                p.x=cx+.68*(p.x-cx);p.y=-3.7+.62*(p.y+3.7)
            v.co=gate@p
            adjusted.append([name,v.index,old,list(v.co)])
        obj.data.update()
    assert len(adjusted)==len(edge_sites)+len(extra)
    print('GRADE',len(diffs),'MOVED',len(moved),flush=True)
    return dict(grading=cfg,vertices=diffs,moved=moved,bed_shifts=adjusted)

def tiers(root,spec,key):
    from buildings.zone_d_sports import _build_d02_west_stand,_build_d03_north_stand
    # Only the seating blocks are regenerated with the existing D-zone builder.
    factory,n=(_build_d02_west_stand,12) if key=='D02' else (_build_d03_north_stand,13)
    obj=factory(dict(spec,id=key+'_tiers_candidate'),root.users_collection[0],n_tiers=n)
    data=root.data
    assert data.users==1
    meshname=data.name
    root.data=obj.data
    B.objects.remove(obj,do_unlink=True)
    B.meshes.remove(data)
    root.data.name=meshname
    trim=B.objects['P06_Trim_'+root.name]
    # Re-project stair nosings, leaving the VIP room, glazing and roof seams intact.
    components(trim,lambda k,c,d,l,h,g:key=='D03' or (abs(c.y)>10.01 and h.z<6.29 and k in ('MAT_Metal_DarkGray','MAT_Metal_Stainless')))
    b=BuildingBM()
    for f in root.data.polygons:
        if root.data.materials[f.material_index].name!='MAT_Track_Red' or f.normal.z<.98:continue
        v=[root.data.vertices[i].co for i in f.vertices]
        longest=max([p-q for p,q in zip(v,v[1:]+v[:1])],key=lambda q:q.length)
        if longest.length<.5:continue
        with b.wing(f.center.x,f.center.y,math.degrees(math.atan2(longest.y,longest.x))):
            b.box((longest.length*.96,.044,.013),(0,0,f.center.z+.006),K)
    return finish(b,root)

def command(root,spec,key):
    # Preserve the two existing side entries, remove the invented central lobby.
    def retain(k,c,d,l,h,g):
        return not (abs(abs(c.x)-28)<.015 and c.y<-6.14 and d.x>=3.88 and h.z<3.63)
    components(root,retain)
    b=BuildingBM()
    for x,w in [(-24,48),(28,40)]:
        with b.wing(x,0):
            b.skirt(w,12,3,z_top=.16,expand=.19,mat_key='stone_base_gray')
            b.box((w,12,7.2),(0,0,3.6),W)
            b.box((w+.16,12.16,.61),(0,0,.45),'stone_ashlar_gray')
            b.cornice(w,12,3.51,.23,.14,'accent_blue_gray')
            gable(b,w,12,7.2,1.23,'roof_metal_lightblue',W,.48)
            for sy in (-1,1):
                for j in range(int(w/4)):
                    u=-w/2+2+4*j
                    for f in (0,1):
                        if not f and sy<0 and abs(u+x-(28 if x>0 else -28))<3:continue
                        pane(b,u,sy*6.046,1.99+f*3.6,2.08,1.62,'glass_semi_refl',sy)
                for j in range(int(w/8)+1):
                    b.box((.26,.16,6.57),(-w/2+.24+j*(w-.48)/int(w/8),sy*6.033,3.96),W)
                for j in range(int(w)+1):
                    b.box((.043,6.68,.045),(-w/2+j,sy*3.23,7.2+1.51-3.23*1.23/6),MET,rot_x_deg=-sy*11.59)
            with b.wing(-4 if x<0 else 0,0):
                b.box((5.65,1.95,.18),(0,6.91,3.41),'accent_blue_gray')
                b.box((6,2.25,.21),(0,7.05,.08),P)
                pane(b,0,6.31,1.64,3.83,2.91,G,1)
                b.box((3.87,.01,3.02),(0,-6.425,1.69),L)
    b.box((7.96,12.5,.18),(4,0,.06),P)
    return finish(b,root)

targets={f'A{i:02}':teaching for i in range(1,9)}
targets['D01']=gym
targets.update({i:dorm for i in ('C03','C04','C05','C07','C09','C10','C12','C13')})
targets.update(C01=canteen,C02=college)
targets.update(B03=west,B04=east)
targets.update(D02=tiers,D03=tiers)
targets['D04']=command
