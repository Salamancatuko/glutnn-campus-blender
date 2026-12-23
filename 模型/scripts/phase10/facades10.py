"""Match end balconies in album 15, 22, 26 and the official photographs of the named blocks.
IDs are P09 identifiers. Keep all eight pivots, all existing floor slabs, entry doors, PBR and glazing.
"""
from kit10 import *
from pavilion10 import trace
G='Teaching wings';H='Gymnasium'
WALL='MAT_Wall_WhiteGray';BL='MAT_Stand_Blue';ACC='MAT_Accent_Orange';CHAR='MAT_Mullion_Charcoal'
SPEC=[('A01_Qizhi','启智楼',-1),('A02_Chongming','景明楼',-1),('A03_Wuhua','物华楼',-1),
    ('A04_Tanyuan','探源楼',-1),('A05_Yunde','藏修楼',-1),('A06_Yucheng','玉成楼',1),
    ('A07_Shangshan','上善楼',-1),('A08_Zhixing','践行楼',1)]
def boxes(o):
    # Detect the original disconnected boxes by shape and material, independent of mesh index order.
    bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
    out=[]
    for v in bm.verts:
        if v.tag:continue
        q=[v];v.tag=True;part=[]
        while q:
            t=q.pop();part.append(t)
            for e in t.link_edges:
                a=e.other_vert(t)
                if not a.tag:a.tag=True;q.append(a)
        if len(part)!=8 or not v.link_faces:continue
        lo=V([min(t.co[i]for t in part)for i in range(3)]);hi=V([max(t.co[i]for t in part)for i in range(3)])
        m=o.data.materials[v.link_faces[0].material_index].name
        out.append((m,(lo+hi)/2,hi-lo,[t.index for t in part]))
    bm.free()
    return out
def teach(key,txt,sign):
    o=B.objects[key];r=o.matrix_world.to_3x3();p=o.location.copy()
    assert abs(r.determinant()-1)<1e-5
    out=boxes(o);omit=[];counts=[];qty=0;letters=0
    b=Batch(key[:3]+'_Balconies',G,p,r);c=Batch(key[:3]+'_Detail',G,p,r)
    for side in ([-1]if key.startswith('A01')else[-1,1]):
        panels=[(m,a,h,v)for m,a,h,v in out if m=='MAT_Accent_BlueGray' and h.y>4 and h.z>12 and h.x<.2 and a.x*side>25]
        front=[(a,h,v)for m,a,h,v in out if m==BL and h.y>6 and abs(h.z-.62)<.002 and a.x*side>24]
        assert len(panels)==1 and len(front)==(3 if key.startswith('A01') else 4),(key,side,len(panels),len(front))
        _,panel,h,_=panels[0]
        x=panel.x-side*h.x/2
        pos=front[0][0].y;width=front[0][1].y+.24
        levs=len(front)+1;fullh=3.7*levs
        def at(dx,dy,z):return V((x+side*dx,pos+dy,z))
        new=[]
        for m,a,d,ids in out:
            if abs(a.y-pos)>width/2+.013 or abs(x-a.x)>1.56:continue
            if (m==BL and d.y>6 and min(abs(d.z-.62),abs(d.z-.09))<.002
               or m==WALL and abs(d.x-1.45)<.002 and abs(d.y-.28)<.002 and abs(d.z-fullh)<.003):
                new.extend(ids)
        assert len(new)==(2*len(front)+2)*8,(key,side,len(new))
        omit.extend(new)
        # Opaque parapets and solid end returns are the only deleted components.
        for j in range(levs):
            z=j*3.7+.2
            col=ACC if j<levs-1 else 'MAT_Accent_BlueGray'
            b.box(at(.581,-.22,z+1.76),(.442,.508,3.533),col)
            for sy in [-1,1]:
                b.box(at(.77,sy*(width/2-.161),z+3.373),(1.443,.246,.254),WALL)
            # A thin setback door frame and glazing bars are in front of the retained P06 pane.
            for t in [-.352,-.196,0,.196,.352]:
                c.box(at(.151,width*t,z+1.773),(.047,.066,1.899),WALL)
            c.box(at(.15,0,z+2.264),(.052,width*.71,.055),WALL)
            if not j:continue
            # Rail is mounted on the unchanged end slab. Both open returns have the same height.
            hspan=width/2-.076
            for z0,d0 in [(.091,.045),(.81,.046),(1.067,.075)]:
                b.box(at(1.439,0,z+z0),(.063,2*hspan+.05,d0),BL)
                for sign2 in [-1,1]:
                    b.box(at(.764,sign2*hspan,z+z0),(1.376,.06,d0),BL)
            count=round(hspan*2/.144)
            for i in range(count+1):
                post=(i==count or i%10==0)
                wide=.062 if post else .028
                c.box(at(1.439,(i/count*2-1)*hspan,z+.536),(wide,wide,1.084),BL)
            for edge in [-1,1]:
                for i in range(9):
                    c.box(at(.149+.144*i,edge*hspan,z+.536),(.028,.034,1.083),BL)
            qty+=count+1+18
            b.box(at(1.426,0,z-.203),(.146,width+.106,.083),WALL)
        # Projecting cream cornices casting a reveal over the open top bay.
        for dx,dy,zz,th in [(2.186,.713,.068,.192),(1.967,.487,-.096,.164),(1.782,.332,-.242,.134)]:
            b.box(at(dx*.5,0,fullh+zz),(dx,width+dy,th),WALL)
        face=panel.x+side*(h.x/2+.001)
        b.box((face+side*.044,panel.y,fullh-1.864),(.094,h.y,3.698),WALL)
        if side==sign:
            for j,s in enumerate(txt):
                loc=V((face+side*.042,panel.y,fullh-5.316-j*2.186))
                label(key[:3]+'_Name_'+str(j),G,s,p+r@loc,1.392,1.413,r@(X*side),metal,.11)
                letters+=1
        counts.append(len(front))
    replace_part(key,omit)
    b.finish(.005);c.finish(.0025)
    assert letters==3
    o['P10_display_name']=txt
    return dict(display_name=txt,side='east' if sign>0 else 'west',balconies=sum(counts),bars=qty,panels_removed=len(omit)//8)
def gym():
    o=B.objects['D01_Gymnasium']
    center=V((-130,71.2,0))
    strokes=np.load(S/'gym_relief.npz')
    for i,side in enumerate([-1,1]):
        r=I if side==-1 else Rz(pi)
        b=Batch('Gym_Frame_'+str(i),H,center,r);f=Batch('Gym_Plaque_'+str(i),H,center,r)
        q=V((0,-19.58,22.24))
        trace(f,strokes,'gym',q,1.068,2.94,I,'MAT_Mullion_Charcoal')
        for pt in f.v:pt.y=q.y+(pt.y-q.y)*6.1
        for j in [-1,1]:
            b.box(q+V((.88*j,-.043,0)),(.084,.106,3.292),sand)
            b.box(q+V((0,-.042,j*1.605)),(1.786,.101,.086),sand)
            b.box(q+V((j*.824,-.047,0)),(.02,.059,3.13),gold)
            b.box((j*3.073,-19.27,22.69),(.354,.526,5.201),WALL)
            for x in [1.879,2.306,2.738,3.18,3.633,4.091,4.521,4.969,5.411]:
                b.box((x*j,-19.002,17.57),(.034,.095,5.88),CHAR)
            for x in [10.,16.,22.,28.]:
                b.box((x*j,-19.324,17.61),(.414,.466,10.012),WALL)
                for z0 in [13.266,21.966]:
                    b.box((x*j,-19.355,z0),(.612,.478,.242),WALL)
        b.box((0,-19.275,24.872),(6.596,.573,.264),WALL)
        for j in range(-5,6):b.box((.538*j,-19.261,25.783),(.206,.272,.939),WALL)
        b.box((0,-19.286,26.313),(6.496,.524,.18),WALL)
        f.finish()['inscription']='体育馆'
        b.finish(.007)
    return dict(plaques=2,reference='25')
def make():
    towers={key:teach(key,txt,side)for key,txt,side in SPEC}
    return dict(source=['15','16','22','25','26','28','29','c02','c03','c04','c05'],
        names_reference='https://nnfx.glut.edu.cn/info/1033/7767.htm',wings=towers,gym=gym())