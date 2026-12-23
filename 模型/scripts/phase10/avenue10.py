"""Ornamental lamp crowns on the gate avenue, matched to #02 and s_3623730/l.
Preserve original six placement transforms, lamp object IDs, night circuit and the four lamp material slots.
"""
from kit10 import *
from plant10 import floret,leaflet
G='Gate planting and lamps'
LAMPS=['Lamp_%03d'%i for i in [33,34,35,36,51,52]]
def template():
    c=Batch('Avenue_Prototype',G)
    glow='MAT_Lamp_Glow'
    c.tube((0,0,-.044),(0,0,.186),.296,basegray,12,.259)
    c.tube((0,0,.148),(0,0,.782),.174,dark,12,.152)
    c.tube((0,0,.766),(0,0,.839),.165,gold,16)
    c.tube((0,0,.816),(0,0,6.759),.071,dark,12,.046)
    for x,y in [(.126,0),(-.126,0),(0,.13),(0,-.13)]:
        d=unit(V((x,y,0)));p=V((x,y,0))
        c.tube(p+Z*.214,p+Z*4.826,.032,dark,8)
        for i in [0,1]:
            pp=[]
            for t in np.linspace(0,1,14):
                pp.append(d*(.13+.926*(1-cos(t*pi/2)))+Z*(4.755+.091*i+(1.003+.089*i)*sin(t*pi/2)))
            c.path(pp,.028,dark if not i else gold,8)
        for t in [.574,.81,1.]:
            b=d*(.13+.926*(1-cos(t*pi/2)))+Z*(4.755+1.003*sin(t*pi/2))
            c.tube(b,b+Z*(.092+.089*sin(t*pi/2)),.018,dark,6)
        c.tube(d*.935+Z*5.903,d*.935+Z*6.04,.053,gold,10,.088)
        c.ball(d*.935+Z*6.208,(.104,.104,.216),glow,14,8)
        c.tube(d*.935+Z*6.409,d*.935+Z*6.463,.046,dark,8,.012)
    for z in [.843,2.673,4.567,4.763]:
        c.tube((0,0,z-.025),(0,0,z+.025),.172,gold,14)
    c.tube((0,0,6.555),(0,0,6.74),.067,gold,12,.138)
    c.ball((0,0,6.942),(.124,.124,.248),glow,18,10)
    c.tube((0,0,7.179),(0,0,7.242),.043,dark,8,.012)
    obj=c.finish()
    data=obj.data
    assert list(data.materials)==list(B.objects[LAMPS[0]].data.materials)
    B.objects.remove(obj,do_unlink=True)
    data.name='P10_Avenue_FiveHeads'
    return data
def lamps():
    new=template()
    src={}
    for k in LAMPS:
        o=B.objects[k]
        assert o.data.name in ('TPL_lamp','TPL_single')
        assert list(new.materials)==list(o.data.materials)
        src[k]=o['P10_saved_mesh']=o.data.name
        o.data=new
        f=Batch('Avenue_Inlays_'+k[-3:],G,o.matrix_world.translation,o.matrix_world.to_3x3())
        for j in range(4):
            a=tau*j/4;d=radial(a)
            f.box(d*.17+Z*.488,(.038,.179,.674),azure,Rz(a))
            f.tube(d*.13+Z*.815,d*.13+Z*4.759,.036,metal,8)
            q=d*.935+Z*6.388
            f.tube(q-Z*.116,q+Z*.074,.105,coat(.047,.34,.674),16,.012)
        f.tube((0,0,7.015),(0,0,7.24),.126,coat(.047,.342,.671),16,.011)
        f.finish()
    return src
def gate():
    old=B.objects['SG_Center_Planter']
    g=Batch('Gate_Blossoms',G,old.matrix_world.translation,old.matrix_world.to_3x3())
    rng=random.Random(691)
    n=0
    for side in [-1,1]:
        for j in range(107):
            a=(j-53)*.0853;y=side*(1.168-.082*max(0.,abs(a)-3.979))
            p=V((a,y,rng.uniform(.609,.744)))
            for i in range(7):
                n1=unit(V((rng.uniform(-.5,.5),rng.uniform(-.46,.61)*side,rng.uniform(.11,.73))))
                mid=p+V((rng.uniform(-.062,.065),rng.uniform(-.112,.112),rng.uniform(-.063,.062)))
                leaflet(g,mid,n1,rng.uniform(.033,.087),tint(olive,rng.uniform(.43,1.61)),rng)
                if i<3:
                    bud=mid+n1*.064
                    g.tube(mid-Z*.115,bud,.0038,olive,5)
                    floret(g,bud,n1,rng.uniform(.037,.073),petal(.739,.012,.025) if j%6 else petal(.904,.027,.108),rng)
                    n+=1
    g.finish()
    return n
def clearances():
    from plant10 import foliage_move
    trees={}
    for k,x,y in [('Tree_St_0002',265.54,-176.57),('Tree_St_0004',265.88,-143.41),
        ('Palm_Ax_027',236.08,-204.925),('Palm_Ax_029',239.823,-186.13),('Palm_Pk_077',369.61,-29.687)]:
        o=B.objects[k]
        assert o.parent is None
        a,b,z=o.location
        assert hypot(x-a,y-b)<2.72
        trees[k]=dict(before=list(o.location))
        o.location=(x,y,height(x,y)+z-height(a,b))
        trees[k]['after']=list(o.location)
    changes={}
    for obj,u,v,delta in [('GN_Grass',264.94885,-203.8754,.67),('GN_Grass',265.4945,-181.9044,.88),('P07_Live_Grass',264.99127,-161.14346,.629)]:
        o=B.objects[obj];count=0
        for q in o.data.vertices:
            a,b,z=o.matrix_world@q.co
            if hypot(a-u,b-v)>.015:continue
            changes.setdefault(obj,{})[q.index]=(a,b+delta,height(a,b+delta)+z-height(a,b))
            count+=1
        assert count==1,(obj,count)
    return dict(trees=trees,tufts=foliage_move(changes))
def make():
    return dict(source=['02','13','s_3623718','s_3623730'],reused_fixtures=lamps(),heads=5,flowers=gate(),clearance=clearances())