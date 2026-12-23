from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

from canteen8 import plane
def slope_slab(b,x,u,y,v,z0,z1,material,base_z):
    plane(b,x,u,y,v,(z0,z1),(z0,z1),material,base_z)
def xiuya(ground):
    # The two original faces of s_3623715 show 16 stone risers with continuous
    # cheek walls. No centre barrier. Retain the gable, porch and wing geometry.
    def take(k,p,d):
        return bool(41.20<p.y<47.7 and 60.95<p.x<73.05 and k in ('MAT_Stone_AshlarGray','MAT_Stone_BaseGray','MAT_Wall_Cream'))
    n=restrict(get('C09_Xiuya_South'),take);log('Xiuya vertices in the old step area',n)
    assert n==64*8
    b=BuildingBM();bed=BuildingBM()
    y0=41.39;y1=47.50;run=(y1-y0)/16;rise=.18
    for j in range(16):
        y=y0+j*run;z=16.+rise*(j+1)
        # Stretcher courses with real shadow joints and a projecting, light stone nosing.
        for x,u in zip([61.7,63.85,66.04,68.21,70.39],[63.85,66.04,68.21,70.39,72.3]):
            b.box((u-x-.0038,run+.0002,z-14.95),((x+u)*.5,y+run*.5,(z+14.95)*.5),st)
        b.box((10.6,.031,.034),(67,y+.004,z-.015),con)
        b.box((10.6,.012,.006),(67,y+.046,z-.001),base)
    # A narrow continuous stone stringer and planted edges either side.
    for x,u,e,f in [(61.19,61.70,59.80,61.19),(72.30,72.81,72.81,74.20)]:
        slope_slab(b,x,u,y0-.01,y1+.02,16.245,19.115,con,14.93)
        slope_slab(bed,e,f,y0,y1,16.17,19.04,'MAT_Grass_Campus',14.91)
        a,c=(e,e+.094) if x<67 else (f-.094,f)
        slope_slab(bed,a,c,y0,y1,16.21,19.08,base,14.83)
        bed.box((f-e,.10,1.16),((e+f)/2,41.4,15.62),base)
    publish_mesh(b,'P08_Stair_C09');publish_mesh(bed,'P08_Beds_C09','P08 • Planting')
def details():
    b=BuildingBM()
    # Guard along the unprotected edges of the high entrance porches. Keep the route open.
    for x0,x1,y,z,f,h,g in [(532.86,540.10,-144.38,8.49,-142.31,-139.96,2.10),
                             (434.66,445.47,-175.11,4.08,-174.25,-171.58,2.88)]:
        x=536. if z>5 else 440.
        for side,a,v in [(-1,x0,f),(1,x1,h)]:
            balustrade(b,(a,y,z),(a,v,z),h=1.04)
            balustrade(b,(a,y,z),(x+side*g,y,z),h=1.04)
    publish_mesh(b,'P08_Porch_Guards')
def run():
    q=read(D/'joins.json');d=np.load(D/'joins.npz')
    for k,row in q['geometry'].items():
        o=slab(k,d[k],d[k+'__tri'],row['mat'],row['drop'],row['mode']=='reuse')
        if row['mode']=='reuse' and k.startswith('P08_') and k!='P08_Floor_Walks':
            for mod in o.modifiers:
                if mod.type=='SOLIDIFY':mod.thickness=row['drop']
    g=collider([ter]);xiuya(g);details()
    f=dict(x=115.39,y0=-.715,y1=.613,width=1.62,z0=6.154,z1=6.904,counts=[5],rest=0.,rise=.15,run=1.328/5,rails=True)
    b=BuildingBM();build_stair(b,'WestBranch',f,g);publish_mesh(b,'P08_Stair_WestBranch')
    save(D/'westbranch.json',f)
    C.view_layer.update()
if __name__=='__main__':
    assert sha(B.filepath)==read(H/'02_before_landscape/checksums.json')['original'].lower()
    run()
    if 'test' not in args():write_file('campus_phase08_edges',dict(seed=sha(B.filepath)))
