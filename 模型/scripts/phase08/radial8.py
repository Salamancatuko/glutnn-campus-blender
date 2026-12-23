from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

def north():
    # Only the low continuous front rail is replaced. All seating, risers, tread lines,
    # existing centre rails and the high terrace rear wall remain on the original mesh.
    obj=get('D03_Stadium_NorthStand')
    keep={'wall':0,'rail':0,'post':0}
    def opening(k,p,d):
        if k=='MAT_Wall_WhiteGray' and abs(p.z-3.36)<.005 and abs(d.z-.4)<.004 and d.x>80:
            keep['wall']+=1;return True
        if k=='MAT_Metal_Stainless':
            if abs(p.z-4.21)<.002 and abs(d.z-.06)<.01 and d.x>80:
                keep['rail']+=1;return True
            if abs(p.z-3.88)<.003 and abs(d.z-.64)<.005 and d.x<.31:
                keep['post']+=1;return True
    n=restrict(obj,opening)
    log('D03 front guard',keep,n)
    assert list(keep.values())==[1,1,53],keep
    rail=BuildingBM();steps=BuildingBM()
    gap=math.degrees(1.9/145.5)
    with rail.wing(-111.1,-135,0,0):
        for a,b in [(72+gap+.002,84-gap/2-.002),(84+gap/2+.002,96-gap/2-.002),(96+gap/2+.002,108-gap-.002)]:
            ns=math.ceil((b-a)/.64)
            rail.arc_tier(140.32,140.52,a,b,ns,3.16,3.56,'wall_white_gray')
            rail.arc_tier(140.304,140.49,a,b,ns,3.557,3.603,st)
            rail.arc_tier(140.39,140.45,a,b,ns,4.18,4.24,ss)
            for angle in np.linspace(a+.026,b-.026,ns+1):
                rail.arc_tier(140.385,140.455,angle-.023,angle+.023,1,3.59,4.2,ss)
    with steps.wing(-111.1,-135,0,0):
        for a,b in [(72,72+gap),(84-gap/2,84+gap/2),(96-gap/2,96+gap/2),(108-gap,108)]:
            for j,(r,l) in enumerate([(139.765,140.125),(140.125,140.488)]):
                z=3.16+(j+1)*(.38/3)
                steps.arc_tier(r,l,a+.003,b-.003,3,3.018,z,'track_red')
                steps.arc_tier(r+.025,r+.057,a+.005,b-.005,3,z-.006,z+.003,metal)
    publish_mesh(rail,'P08_Arcade_D03_Guards')
    publish_mesh(steps,'P08_Stair_D03')
    save(D/'north_arc.json',dict(old_front_rail=keep,replaced_vertices=n,
       mouths=4,extra_treads=8,front_z=3.16,rise=.38/3,old_foot=3.54,old_risers=26))
