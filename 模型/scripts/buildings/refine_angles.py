"""Local mesh edits against the P06.5 sealed baseline. All coordinates in metres."""
import bpy,bmesh,math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from buildings.errata_720yun import (components, getmat, pane, gable, rail, poly, W,C,Y,R,K,T,J,G,L,P,MET,BL)
from common.building_kit import BuildingBM
from common.arch_primitives import add_open_arch_wall
B=bpy.data
IV='wall_ivory_white'
# End faces of the west and east blocks, measured in the saved scene.
bridges=[(484.35,-89.32,-2.0,10.35,17.65,6.87),
         (484.91,-141.58,15.1,11.3,15.28,6.20)]
def mesh(b,root):
    name='P066_'+root.name
    assert B.objects.get(name) is None
    data=B.meshes.new(name)
    bmesh.ops.recalc_face_normals(b.bm,faces=list(b.bm.faces))
    b.bm.to_mesh(data)
    b.bm.free()
    for k in b.mat_keys:data.materials.append(getmat(k))
    data.update()
    assert not data.validate(),name
    ob=B.objects.new(name,data)
    root.users_collection[0].objects.link(ob)
    ob.parent=root
    return ob

def gate(o):
    b=BuildingBM()
    # The dark horizontal cap is actually a through opening below the tiled roof.
    def remove(k,c,d,lo,hi,vs):
        if abs(c.x+17.5)<.02 and lo.z>=7.05:
            for v in vs:v.co.z+=.33
        return (abs(c.x+17.5)<.02 and ((abs(c.z-6.81)<.02 and d.x>4) or
                (k=='MAT_Stone_BaseGray' and abs(c.z-5.54)<.01)))
    assert components(o,remove)>0
    for x in (-19.77,-15.23):
        for y in (-1.58,5.58):
            b.box((.45,.45,1.18),(x,y,6.965),W)
            b.box((.61,.61,.12),(x,y,6.64),W)
            b.box((.28,.32,2.13),(x,y,5.49),W)
    for z,w,d,h in [(6.51,5.13,7.74,.14),(6.60,5.28,7.88,.08),(7.37,5.42,8.04,.10)]:
        b.box((w,d,h),(-17.5,2,z),W)
    for sy in (-1,1):
        b.box((1.99,.045,1.16),(-17.5,2+sy*3.899,5.54),W)
    return mesh(b,o)

def library(o):
    b=BuildingBM()
    # Align both flat links to the administration pavilion north wall at world y=-58.5.
    scale=20.83/17.2
    def extend(k,c,d,lo,hi,vs):
        if c.y>=-14.74 or abs(c.x)<24.5 or hi.z>11.95:return False
        if k=='MAT_Window_DarkRecess' and d.x>6 and d.y>16 and d.z>6:return True
        for v in vs:
            q=max(0.,(-14.4-v.co.y)/17.2)
            if c.x<0:v.co.x-=4.1*q
            v.co.y=-14.4+(v.co.y+14.4)*scale
        return False
    assert components(o,extend)>0
    components(B.objects['P06_Trim_'+o.name],extend)
    # Inner abutments, soffit and roof upstands. Leave the passage open.
    for x in (-30.5,29.5):
        shift=4.10 if x<0 else 0.
        def part(w,y,d,z,h,key,xoff=0):
            start=len(b.bm.verts)
            b.box((w,d*scale,h),(x+xoff,-14.4+(y+14.4)*scale,z),key)
            if shift:
                b.bm.verts.ensure_lookup_table()
                for i in range(start,len(b.bm.verts)):
                    v=b.bm.verts[i]
                    v.co.x-=shift*(-14.4-v.co.y)/20.83
        for y,depth in [(-28.75,5.66),(-16.75,4.66)]:
            part(5.96,y,depth,3.5,6.98,'stone_ashlar_gray')
        part(5.95,-22.5,6.9,6.35,1.28,IV)
        for sign in (-1,1):part(.17,-23.0,17.02,11.66,.40,IV,sign*3.67)
    return mesh(b,o)

def admin(o):
    b=BuildingBM()
    # Flat-capped red service returns beside the inner roof towers, seen looking east.
    for sign in (-1,1):
        x=sign*16.9
        b.box((3.24,3.40,10.56),(x,8.57,13.77),'wall_admin_brick')
        b.box((3.60,3.78,.26),(x,8.57,19.09),IV)
        b.box((3.13,3.26,.09),(x,8.57,19.26),'roof_flat_gray')
        for a in (-1,1):
            b.box((.16,3.72,.30),(x+a*1.68,8.57,19.30),IV)
            b.box((3.25,.16,.30),(x,8.57+a*1.77,19.30),IV)
        # Continue the white vertical joint through the otherwise blank upper wall.
        b.box((.12,.11,5.04),(sign*27.23,2.9,13.98),IV)
        b.box((.16,.16,6.64),(x-sign*.85,10.33,15.35),W)
        b.box((1.04,.16,.17),(x-sign*.41,10.33,18.65),W)
        b.box((3.26,3.36,.28),(x,8.57,8.53),IV)
        for xx in (x-1.33,x+1.33):
            b.box((.43,.46,9.29),(xx,9.93,3.99),'stone_ashlar_gray')
    return mesh(b,o)

def court(o):
    old=B.objects['P065_'+o.name]
    olddata=old.data
    assert olddata.users==1
    B.objects.remove(old,do_unlink=True)
    B.meshes.remove(olddata)
    b=BuildingBM()
    for x,y,a,left,right,ground in bridges:
        # The existing road is offset to the west. Keep the arch above the road centre.
        base=ground-8.15
        with b.wing(x-534,y+112,a):
            width=left+right
            mid=(right-left)/2
            for story in (0,1):
                first=len(b.bm.verts)
                z=11.14-8.15+story*3.70
                b.box((width+.66,4.42,.31),(mid,0,z-.155),IV)
                b.box((width+.60,4.51,.145),(mid,0,z-.36),T)
                for side in (-1,1):
                    rail(b,mid,side*2.07,z,width+.2)
                    b.box((width+.47,.13,.10),(mid,side*2.205,z-.04),W)
                b.bm.verts.ensure_lookup_table()
                for i in range(first,len(b.bm.verts)):
                    v=b.bm.verts[i]
                    v.co.z+=.71*((b.xform.inverted()@v.co).x+left)/width
            for px in (-left+1.10,right-1.32,(right+5.7)/2):
                top=6.39+.71*(px+left)/width
                for sy in (-1,1):
                    b.box((.48,.5,top+5),(px,sy*1.87,(top-5)*.5),C)
            # 720yun L/R portal clear width about 0.59 of the masonry envelope.
            for sy in (-1,1):
                start=len(b.bm.verts)
                add_open_arch_wall(b,-5.72,5.72,base-2.25,base+9.08,sy*2.64,.66,True,
                                   [(0,6.96,base+4.35)],J,C,24)
                # Compress only the arch rise, leaving the opening and the 3 upper arches intact.
                b.bm.verts.ensure_lookup_table()
                for i in range(start,len(b.bm.verts)):
                    v=b.bm.verts[i]
                    dz=v.co.z-base
                    if 4.05<dz<8.22:
                        v.co.z=base+7.49+(dz-7.83)*.52
                b.box((11.85,.97,.32),(0,sy*2.64,base+9.09),W)
                b.box((.48,.87,.71),(0,sy*2.64,base+7.58),C)
                add_open_arch_wall(b,-4.97,4.97,base+9.31,base+12.51,sy*2.12,.52,True,
                                   [(j*2.99,2.62,base+10.75) for j in (-1,0,1)],C,T)
                for u in (-4.47,-1.49,1.49,4.47):b.box((.56,.6,.18),(u,sy*2.15,base+10.84),T)
            for sign in (-1,1):
                b.box((2.21,4.74,11.20),(sign*4.60,0,base+3.37),J)
                b.box((.42,4.2,3.21),(sign*4.77,0,base+10.92),C)
            b.box((11.54,5.58,.25),(0,0,base+9.24),W)
            b.cornice(10.32,4.99,base+12.46,.41,.44,W)
            b.hip_roof(10.52,5.55,base+12.86,1.37,.65,R,R)
    return mesh(b,o)

def clinic(o):
    # Nested lower hips over the east end bay. No changes to floors under the canopy.
    b=BuildingBM()
    def take(k,c,d,lo,hi,vs):
        if k=='MAT_Roof_RedTile' and lo.z>10:return True
        if c.x>28 and d.x<.6 and hi.z<10.3:return True
        return False
    components(o,take)
    # Roof on the long bar, two staggered cross hips at the near end of the photo.
    with b.wing(-2.5,0):
        b.hip_roof(52.0,20.35,10.46,3.71,.57,R,R)
    for x,w,depth,base,rise in [(22.1,13.7,19.78,10.36,3.05),(27.12,7.14,12.18,10.24,2.13)]:
        with b.wing(x,0,90):
            b.cornice(depth,w,base-.20,.21,.33,W)
            b.hip_roof(depth,w,base,rise,.48,R,R)
    # Side porch visible on the south face. Reuse the existing canopy and columns.
    with b.wing(0,-11.06):
        b.hip_roof(9.62,2.28,3.47,.72,.31,R,R)
    # Narrow high-level clerestory on the projecting end. Original blue-grey plinth.
    with b.wing(29.16,0,90):
        b.box((11.7,2.51,9.20),(0,0,2.49),'accent_blue_gray')
        b.box((11.74,2.54,3.05),(0,0,8.60),W)
        for u in (-2.36,2.36):
            pane(b,u,-1.30,8.62,1.44,1.94,'glass_semi_refl')
            for f in (1.66,5.06):
                pane(b,u,-1.295,f,1.38,1.79,G)
    for sy in (-1,1):
        b.box((.26,4.22,3.41),(28.15,sy*7.90,8.38),W)
        b.box((.24,4.23,6.84),(28.15,sy*7.90,3.29),'accent_blue_gray')
    return mesh(b,o)

def xiuya(o):
    b=BuildingBM()
    # The 45-degree corner tower survives. The upper silhouette is lower and wider.
    def shape(k,c,d,l,h,vs):
        if k=='MAT_Roof_RedTile' and c.y>17 and l.z>16:
            for v in vs:
                v.co.z=16.18+(v.co.z-16.18)*.75
                v.co.x=2+(v.co.x-2)*1.02
                v.co.y=21.5+(v.co.y-21.5)*1.02
        if k=='MAT_Metal_DarkGray' and c.y>17 and c.z>19.9:
            return True
    components(o,shape)
    # The west stair cap peeks over the northern roof in 4052727/r.
    with b.wing(-26.0,-1.0):
        b.box((6.8,5.6,4.23),(0,0,17.60),Y)
        b.cornice(6.9,5.68,19.70,.22,.28,W)
        b.hip_roof(7.13,5.76,19.91,1.22,.41,R,R)
        for x in (-1.5,1.5):
            b.box((2.44,.12,.83),(x,-2.815,19.12),K)
            for j in range(5):b.box((2.44,.11,.034),(x,-2.90,18.85+.144*j),W)
    with b.wing(-2,-1):
        b.hip_roof(5.10,4.35,21.056,.93,.39,R,R)
    return mesh(b,o)

def north_dorm(o):
    # Two roof fields resolve separately in the orthophoto. Preserve facade details.
    b=BuildingBM()
    def adjust(k,c,d,l,h,vs):
        if k=='MAT_Roof_RedTile' and l.z>15.4:
            if c.y>0:
                for v in vs:
                    v.co.x*=44.5/45.10
                    v.co.y=7.+(v.co.y-7.)*22.66/23.10
            else:
                for v in vs:
                    v.co.x=2+(v.co.x-2)*46.15/44.98
                    v.co.y=-12+(v.co.y+12)*17.78/17.04
    components(o,adjust)
    # Recessed gutter at the meeting of the two pitches.
    b.box((42.56,.37,.13),(.95,-3.88,15.99),MET)
    for j in (-1,1):
        b.box((42.6,.07,.10),(.95,-3.88+j*.166,16.066),K)
    return mesh(b,o)

def boya(o):
    # The two inner blocks in the old generator were full width, solid and roofed.
    # The orthophoto resolves two slender, light, flat links separated by open courts.
    b=BuildingBM()
    removing=False
    spans=[]
    def links(k,c,d,l,h,vs):
        nonlocal removing
        if k=='MAT_Stone_BaseGray' and d.x>10 and d.y>10 and l.z<-3.5:
            removing=min(abs(c.x-u) for u in (-10,22))<.01
            if removing:spans.append(round(c.x))
        return removing
    components(o,links)
    assert spans==[-10,22],spans
    for x,w in [(-15.6,4.7),(21.8,5.1)]:
        with b.wing(x,-2.62):
            for i in range(6):
                z=.12+i*3.06
                b.box((w,13.12,.24),(0,0,z-.12),W)
                for side in (-1,1):
                    if i<5:
                        for y in (-6.21,0,6.21):
                            b.box((.40,.42,3.08),(side*(w*.5-.215),y,z+1.45),Y)
                    else:
                        b.box((.18,13.15,.34),(side*(w*.5-.11),0,z+.13),W)
                if 0<i<5:
                    with b.wing(0,0,90):
                        for sign in (-1,1):rail(b,0,sign*(w*.5-.13),z,12.67)
            b.box((w-.4,12.8,.095),(0,0,15.46),'roof_flat_gray')
            for y in (-6.16,0.,6.16):
                for sign in (-1,1):b.box((.48,.54,4.55),(sign*(w*.5-.215),y,-2.21),'stone_base_gray')
    return mesh(b,o)

def west_stand(o):
    b=BuildingBM()
    # Red stair flights border 12 continuous concrete tiers per wing, no loose chairs.
    def seat(k,c,d,l,h,vs):
        if k=='MAT_Stand_Blue' and abs(d.x-.42)<.01 and abs(d.y-.49)<.01:return True
    removed=components(o,seat)
    assert removed>1000
    for sign in (-1,1):
        cy=sign*19.30
        for j in range(12):
            z=.4+4.8*j/11
            x=6.25-11.5*j/12
            b.box((.066,15.20,.27),(x+.016,cy,z-.305),BL)
            b.box((.091,15.19,.024),(x-.032,cy,z+.006),K)
        # Top guard rail, separate from the twelve seats.
        b.box((.075,18.26,.08),(-5.75,cy,6.74),MET)
        for i in range(62):
            b.box((.038,.038,.58),(-5.75,cy-9.1+i*18.2/61,6.45),K)
    return mesh(b,o)

def north_stand(o):
    # 6 ordinary strips, one wider aisle and 6 ordinary strips.
    # Re-map all radii, including the red steps and P06.5 nosings.
    b=BuildingBM()
    a=140.5
    width=9.2
    t=width/13
    narrow=width/13.60
    def remap(q):
        i=min(12,max(0,int(q/t)))
        return narrow*(i+(0.6 if i>6 else 0)+(q/t-i)*(1.6 if i==6 else 1))
    for item in (o,B.objects['P065_'+o.name]):
        for v in item.data.vertices:
            r=math.hypot(v.co.x,v.co.y)
            q=r-a
            if 0<q<width:
                scale=(a+remap(q))/r
                v.co.x*=scale
                v.co.y*=scale
        item.data.update()
    # Deep blue leading edges and drainage joint along the transverse aisle.
    gap=math.degrees(1.90/145.5)
    for start,end in [(72+gap,84-gap/2),(84+gap/2,96-gap/2),(96+gap/2,108-gap)]:
        for j in range(13):
            r=a+remap(j*t)
            z=.35+j*.30
            b.arc_tier(r-.017,r+.043,start+.02,end-.02,8,z-.067,z+.009,K)
        r=a+remap(6*t)
        b.arc_tier(r+.03,r+.99,start+.02,end-.02,8,2.144,2.279,BL)
    return mesh(b,o)

def command(o):
    # Fixed 96 m envelope, new W / opening / E split of 42 / 9 / 45.
    # Transform complete components so each glazing pair stays registered.
    def shift(k,c,d,l,h,vs):
        for v in vs:
            if c.x<.9:v.co.x=-48.+(v.co.x+48.)*42/48
            elif c.x>7:v.co.x=3+(v.co.x-8.)*45/40
            else:v.co.x=-1.5+(v.co.x-4.)*9/8
            v.co.y*=.875
    for item in (o,B.objects['P065_'+o.name]):components(item,shift)
    b=BuildingBM()
    for cx,w in [(-27,42),(25.5,45)]:
        for sy in (-1,1):
            b.box((w+.69,.19,.14),(cx,sy*5.67,7.30),MET)
            for px in (cx-w/2+.26,cx+w/2-.26):
                b.box((.094,.11,7.13),(px,sy*5.387,3.66),MET)
    return mesh(b,o)

targets={'B01':gate,'B02a':library,'B02b':admin,'B04':court,'C04b':clinic,'C11':xiuya,
         'C14':north_dorm,'C15':boya,'D02':west_stand,'D03':north_stand,'D04':command}

def zones():
    for x,y,angle,l,r,z in bridges:
        az=math.radians(angle)
        yield x+math.cos(az)*(r-l)*.5,y+math.sin(az)*(r-l)*.5,l+r+1.,6.40,angle
    yield 123,-48,13,20,0
    yield 184,-48,14,20,0
    yield -308.7,-106,4.9,13.2,0
    yield -112.5,-199,9.3,11.,0
    yield -139.6,128.38,4.7,12.84,0
    yield -102.2,128.38,5.1,12.84,0

def get_mask():
    from buildings.env_props import SpatialMask
    from buildings.errata_720yun import pads
    mask=SpatialMask()
    for x,y,w,d,a in [*zones(),*((x,y,w,d,0) for k,x,y,w,d,z in pads() if k!='B04')]:
        angle=-math.radians(a)
        mask.rect_zones.append((x,y,w/2,d/2,math.cos(angle),math.sin(angle),math.hypot(w,d)/2))
    return mask

def environment(prev_grade):
    from common.build_terrain import apply_grading
    mask=get_mask()
    terrain=B.objects['Campus_Terrain_Graded']
    assert 'Env_Terrain' in [c.name for c in terrain.users_collection]
    data=terrain.data
    xyz=np.empty((len(data.vertices),3),np.float32)
    data.vertices.foreach_get('co',xyz.ravel())
    original=xyz[:,2].copy()
    # Undo only the former B04 path and the former D04 opening, before local regrading.
    for i,old,new in prev_grade['vertices']:
        if xyz[i,0]>496 or (-125<xyz[i,0]<-93 and xyz[i,1]<-189):
            xyz[i,2]=old
    cfg=[]
    def pad(x,y,w,d,z,blend=1.35):
        cfg.append(dict(cx=x,cy=y,width=w,depth=d,target_z=z,blend_m=blend))
    for x,y,angle,l,r,z in bridges:
        az=math.radians(angle)
        for side in (-1,1):
            # Pier footing pads only. Leave the middle of the through road ungraded.
            u=side*4.80
            pad(x+u*math.cos(az),y+u*math.sin(az),2.0,5.95,z+side*.29,.95)
    pad(121.5,-48.15,8.4,18.5,2.38)
    pad(183.5,-48.15,7.8,18.5,2.38)
    pad(-308.8,-106,3.27,12.3,3.85,1.2)
    pad(-112.5,-199,9.3,11.,-1.5)
    pad(-139.6,128.38,4.7,12.84,14.98)
    pad(-102.2,128.38,5.1,12.84,14.98)
    heights=apply_grading(*xyz.T,cfg)
    changes=[]
    for i in np.flatnonzero(abs(heights-original)>.0001):
        data.vertices[int(i)].co.z=heights[i]
        changes.append([int(i),float(original[i]),float(data.vertices[int(i)].co.z)])
    data.update()
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    bvh=BVHTree.FromObject(terrain,dg)
    def inside(x,y,m):
        for cx,cy,w,d,a in zones():
            t=math.radians(a)
            dx,dy=x-cx,y-cy
            if abs(dx*math.cos(t)+dy*math.sin(t))<w/2+m and abs(-dx*math.sin(t)+dy*math.cos(t))<d/2+m:
                return True
        return False
    used=[v.co.xy.copy() for name in ('GN_Canopy','GN_Copse') for v in B.objects[name].data.vertices]
    used.extend(o.location.xy.copy() for o in B.collections['Env_Props'].all_objects if o.name.startswith(('Tree_','Palm_','HillTree_')))
    moves=[]
    def transplant(x,y,m,index):
        for j in range(1,2600):
            r=3.+j*.043
            az=2.39996323*(j+index)
            u,v=x+r*math.cos(az),y+r*math.sin(az)
            if 474<u<517 and -161<v<-79:continue
            if not mask.is_clear_for_tree(u,v,m,2.45):continue
            if any((u-t.x)**2+(v-t.y)**2<13 for t in used):continue
            p=bvh.ray_cast((u,v,200),(0,0,-1))[0]
            if p is None:continue
            used.append(p.xy.copy())
            return (u,v,p.z-.11)
        raise ValueError((x,y,m))
    for o in B.objects:
        if not o.name.startswith('GN_'):continue
        for i,v in enumerate(o.data.vertices):
            x,y,z=v.co
            if not inside(x,y,12):continue
            m=4.2*o.data.attributes['P06Scale'].data[i].value if o.name in ('GN_Canopy','GN_Copse') else .6
            if not inside(x,y,m):continue
            old=v.co[:]
            v.co=transplant(x,y,max(m,1.),i)
            moves.append([o.name,i,old,v.co[:]])
        o.data.update()
    for o in B.collections['Env_Props'].all_objects:
        if not o.name.startswith(('Tree_','Palm_','HillTree_')):continue
        x,y,z=o.location
        if not inside(x,y,4.9):continue
        old=o.location[:]
        o.location=transplant(x,y,5.6,len(moves))
        moves.append([o.name,None,old,o.location[:]])
    bpy.context.view_layer.update()
    return dict(grading=cfg,vertices=changes,moved=moves,bed_shifts=[],zones=list(zones()),bridge_parameters=bridges)
