"""Use packed material datablocks and the campus building kit. No orphan materials."""
from scene8 import *
from sport import tube
from buildings.errata_720yun import components
con='concrete_plaza';st='stone_ashlar_gray';base='stone_base_gray'
metal='metal_dark_gray';ss='metal_stainless';cream='wall_cream';sand='canopy_sandstone'
def mat(key):
    if B.materials.get(key):return B.materials[key]
    return getmat(key)
def publish_mesh(bb,name,group='P08 • Pedestrian'):
    if not len(bb.bm.faces):bb.bm.free();return
    assert not B.objects.get(name)
    o=fetch(name,group);d=o.data
    bmesh.ops.recalc_face_normals(bb.bm,faces=list(bb.bm.faces))
    bb.bm.to_mesh(d);bb.bm.free()
    for key in bb.mat_keys:d.materials.append(mat(key))
    d.update()
    assert not d.validate(verbose=False),name
    return o
def slab(name,v,t,key,drop=.0,reuse=False):
    o=get(name) if reuse else fetch(name,'P08 • Pedestrian')
    assert np.allclose(np.array(o.matrix_world),np.eye(4)) or not np.array(o.matrix_world).any()
    m=o.data
    if reuse:
        assert m.users==1 and len(m.materials)==1 and m.materials[0]==mat(key)
        m.clear_geometry()
    else:m.materials.append(mat(key))
    m.from_pydata(v.tolist(),[],t.tolist());m.update()
    if drop and not reuse:
        mod=o.modifiers.new('Stone edge','SOLIDIFY');mod.thickness=drop;mod.offset=-1;mod.use_rim_only=False
    assert len(m.vertices)==len(v) and not m.validate(verbose=False),name
    return o
def restrict(o,selector):
    # Remove or adjust only explicitly selected independent solids. Work in world coordinates.
    mm=o.matrix_world.copy();iv=mm.inverted()
    def op(k,c,d,a,b,vs):
        p=mm@c
        hit=selector(k,p,d)
        if hit is True:return True
        if callable(hit):
            for v in vs:
                q=mm@v.co;hit(q);v.co=iv@q
        return False
    return components(o,op)
def balustrade(b,p,q,w=.029,h=1.035,low=True):
    s=V(p);e=V(q)
    n=max(1,math.ceil((e-s).length/1.35))
    for i in range(n+1):
        u=s.lerp(e,i/n)
        tube(b,tuple(u-V((0,0,.085))),tuple(u+V((0,0,h))),w,metal,10)
        tube(b,tuple(u-V((0,0,.014))),tuple(u+V((0,0,.056))),w*1.86,ss,10)
    for dz in ([.46,h] if low else [h]):
        tube(b,s+V((0,0,dz)),e+V((0,0,dz)),w*(1.32 if dz==h else .74),ss,12)
def build_stair(b,k,f,g):
    x=f['x'];y=f['y0'];w=f['width'];z=f['z0'];rise=f['rise'];run=f['run'];rest=f['rest']
    def at(u,v):return (-v,u) if k=='B02a_W' else (u,v)
    openbase=f.get('openbase',False)
    with b.wing(0,0,90 if k=='B02a_W' else 0):
        for j,n in enumerate(f['counts']):
            for i in range(n):
                t=y+(i+.5)*run;top=z+rise*(i+1)
                bed=min(hit(g,*at(u,v)) for u in (x-w/2,x,x+w/2) for v in (t-run/2,t,t+run/2))
                drop=.255 if openbase and t>-49.06 else max(.48,top-bed+.32)
                b.box((w,run+.001,drop),(x,t,top-drop/2),con)
                # A recessed, low-contrast stone nosing and two narrow anti-slip rebates.
                b.box((w-.04,.042,.016),(x,t-run/2+.023,top-.0065),st)
                for rib in (.058,.079):
                    b.box((w-.14,.007,.0035),(x,t-run*.5+rib,top+.00025),base)
                for s in (-1,1):
                    b.box((.16,run+.001,drop+.123),(x+s*(w/2+.08),t,top-drop/2+.061),base)
            for s in (-1,1):
                u=x+s*(w/2+.078)
                if f['rails']:
                    balustrade(b,(u,y+.02,z+rise*.94),(u,y+n*run-.025,z+n*rise+.026),h=1.032)
            y+=run*n;z+=rise*n
            if j+1<len(f['counts']):
                t=y+rest/2
                bed=min(hit(g,*at(u,t)) for u in (x-w/2,x,x+w/2))
                drop=max(.55,z-bed+.3)
                b.box((w,rest+.001,drop),(x,t,z-drop/2),con)
                for s in (-1,1):
                    u=x+s*(w/2+.08)
                    b.box((.16,rest+.001,drop+.12),(u,t,z-drop/2+.058),base)
                    if f['rails']:
                        tube(b,(u,y-.025,z+1.058),(u,y+rest+.02,z+rise*.94+1.032),.038,ss,10)
                        tube(b,(u,y-.025,z+.486),(u,y+rest+.02,z+rise*.94+.46),.022,ss,8)
                        if rest>1.46:tube(b,(u,t,z+.08),(u,t,z+1.068),.03,metal,8)
                y+=rest
    assert abs(y-f['y1'])<.0001 and abs(z-f['z1'])<.0001,(k,y,z)
def write_file(stem,record):
    C.view_layer.update();base=read(D/'frozen.json')
    assert sign()==base['assetset'],'asset registry changed'
    assert len(B.materials)==77 and not any(re.search(r'\.\d\d\d$',m.name) for m in B.materials)
    assert Path(B.filepath).name!=stem+'.blend' and stem.startswith('campus_phase08_')
    s=M/(stem+'.blend');tmp=M/(stem+'_pending.blend')
    if s.exists():
        assert (D/(stem+'.json')).exists() and sha(s)==read(D/(stem+'.json'))['sha256']
    assert not tmp.exists()
    scene['campus_revision']=stem;scene['pedestrian_source']=SEED
    C.preferences.filepaths.save_version=0
    r=bpy.ops.wm.save_as_mainfile(filepath=str(tmp),compress=True,relative_remap=False,copy=True)
    assert 'FINISHED' in r and tmp.stat().st_size>200000000
    os.replace(tmp,s)
    save(D/(stem+'.json'),dict(**record,sha256=sha(s),time=stamp(),objects=len(B.objects)))
    log(stem,sha(s),len(B.objects))
