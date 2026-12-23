"""A single exterior switchback between the existing C01 plaza and the main glazed doors."""
from kit8 import *
def plane(b,x,u,y,v,z0,z1,matkey,low=2.86):
    def z(z):return z if isinstance(z,tuple) else (z,z)
    a,c=z(z0);d,e=z(z1)
    verts=[b._new_vert(p) for p in [(x,y,low),(u,y,low),(x,v,low),(u,v,low),(x,y,a),(u,y,d),(x,v,c),(u,v,e)]]
    for ring in ((0,2,3,1),(4,5,7),(4,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)):
        b._make_face([verts[j] for j in ring],b.mat_idx(matkey))
def canteen():
    def remove(k,c,d):
        return bool((k=='MAT_Concrete_Plaza' and abs(c.x+220.5)<.02 and abs(c.y+105.)<.02 and c.z<4.1) or
                    ('Stone' in k and abs(c.x+227)<.01 and -104.45<c.y<-102.32 and 10.9<d.x<11.1 and c.z<4.1))
    n=restrict(get('C01_Canteen'),remove)
    log('C01 former sloping board and stairs',n)
    assert n==5*8  # restrict returns a vertex count
    b=BuildingBM()
    # Broad landing sits flush with the existing glass line. Short run meets old brick paving.
    plane(b,-232.5,-219.42,-104.68,-102.382,4.01,4.01,st)
    f=dict(x=-227.,y0=-106.36,y1=-104.68,width=10.68,z0=3.365,z1=4.01,counts=[4],rest=0.,rise=.645/4,run=.42,rails=True)
    build_stair(b,'C01',f,collider([ter]))
    # 1.90 m clear ramp with a 2.10 m turning square and a gradual crossfall at its foot.
    plane(b,-219.42,-211.13,-104.68,-102.68,4.01,3.59,con)
    plane(b,-211.13,-209.03,-106.94,-102.68,3.59,3.59,con)
    plane(b,-220.80,-211.13,-106.94,-104.89,(3.346,3.384),3.59,con)
    plane(b,-220.81,-211.13,-104.89,-104.68,4.01,3.59,base)
    for x0,x1,y,z0,z1 in [(-219.45,-211.15,-102.73,4.01,3.59),(-221.5,-219.45,-104.77,4.01,4.01),
                           (-219.45,-211.15,-104.77,4.01,3.59),(-220.65,-211.15,-104.95,3.385,3.59),
                           (-220.65,-211.15,-106.89,3.346,3.59),(-211.15,-209.07,-106.89,3.59,3.59),(-211.15,-209.07,-102.73,3.59,3.59)]:
        plane(b,x0,x1,y-.05,y+.05,z0+.084,z1+.084,base,3.2)
        balustrade(b,(x0,y,z0+.034),(x1,y,z1+.034),h=.91)
    balustrade(b,(-209.07,-106.89,3.624),(-209.07,-102.73,3.624),h=.91)
    plane(b,-209.12,-209.03,-106.94,-102.68,3.674,3.674,base)
    publish_mesh(b,'P08_Stair_C01')
    save(D/'canteen.json',dict(flight=f,occupied=[[-232.6,-106.37,-221.47,-102.37],[-221.5,-106.95,-209.01,-102.37]],
                ramps=[dict(run=8.29,rise=.42),dict(run=9.67,rise=[.206,.244])],turn=2.1))
