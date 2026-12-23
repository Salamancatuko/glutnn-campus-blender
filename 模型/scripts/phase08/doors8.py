"""Reuse existing covered landings. Replace infill only in selected lower bays.
Entrance models are exterior door assemblies, not reconstructed interiors.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *
from collections import defaultdict
G='glass_semi_refl';L='P06_Low_E';black='MAT_Mullion_Charcoal';stone='MAT_Stone_AshlarCool';glow='MAT_Canopy_Sandstone'
entries={};moves=defaultdict(Counter)
def origin(x,y,r,u,v):
    a=math.radians(r);return x+math.cos(a)*u-math.sin(a)*v,y+math.sin(a)*u+math.cos(a)*v
def add(key,root,x,y,r,z,w,clear=False,canopy=False,depth=.24,h=2.74,door=2.08,kind='dorm'):
    entries[key]=dict(root=root,x=x,y=y,r=r,z=z,width=w,clear=clear,canopy=canopy,depth=depth,height=h,door=door,kind=kind)
def list_entries():
    # Canteen east ribbon bay between two continuous piers. Existing entrance roof remains.
    add('C01east','C01',-197.,-63.92,90,3.699,4.08,depth=.36,h=3.25,door=2.31,kind='service')
    add('C02','C02',-229.08,-180.50,0,2.369,3.27,True,h=2.97)
    add('C02north','C02',-229.,-118.06,180,3.075,3.38,True,False,h=2.53)
    # South porticoes. Pillars, door panels and canopies placed by the previous generator were
    # obscured by the generic ground-storey gallery in front of them.
    x,y=origin(-319.,-192.,21,0,-7.5)
    add('C03','C03',x,y,21,-.312,4.83,True,depth=.435)
    add('C04','C04',-327,-159.5,0,2.036,4.83,True,depth=.435)
    add('C04b','C04b',-338,-116,0,3.935,3.48,False,False,.50,2.76,2.26,'service')
    add('C05','C05',-299.06,-26.06,90,5.686,3.09,True)
    add('C05N','C05',-329,17.50,180,5.692,3.24,True,True)
    add('C07','C07',-315.0,48.53,0,10.981,5.93,True,False,.225,2.72,2.2)
    add('C07E','C07',-306.06,89.,90,10.994,3.38,True,True)
    add('C09','C09',67,52.97,0,18.88,2.94,False,False,.21,2.96,2.5,'service')
    add('C09rear','C09',44,73.2,180,18.734,3.28,True)
    add('C10','C10',44.52,100.,0,22.157,3.23,True)
    add('C10main','C10',60.,100.,0,22.157,4.82,True,False,.435)
    add('C10rear','C10',61,114.,180,22.155,3.25,True,True)
    add('C11','C11',56.,137.,0,25.568,4.86,True,False,.435)
    x,y=origin(-268,181,14,0,-7.94)
    add('C12','C12',x,y,14,16.047,4.86,True,False,.435)
    add('C13','C13',-189.,177.,0,17.205,4.86,True,False,.435)
    add('C13side','C13',-177.065,177.,0,17.205,3.23,True)
    add('C14','C14',-91.79,164.03,0,18.232,3.20,True)
    add('C15','C15',-130.98,108.03,0,13.58,6.01,True,False,.25,2.73,2.27)
    # At the top of the east stair, keep the existing narrow glazed bay, surround and mullions.
    add('B02aE','B02a',189.12,-38.12,0,6.35,3.36,False,False,.454,2.76,2.04,'stone')
    # Opaque inner sill of the large curtain wall in the gym.
    add('D01','D01',-130.,52.24,0,11.34,4.19,False,False,.272,2.54,2.32,'service')
def clear_bays():
    # Identify separate panels within the chosen bay. Never touch the structural wall,
    # adjacent facade, long stringers, roof, or the remainder of the building.
    keys=defaultdict(list)
    for k,d in entries.items():
        if d['clear']:keys[d['root']].append((k,d))
    for root,regions in keys.items():
        obj=get(build[root]['id'])
        def clean(k,c,dims):
            for tag,row in regions:
                if c.z-row['z']>2.82 or c.z-row['z']<-.42:continue
                u,v=origin(0,0,-row['r'],c.x-row['x'],c.y-row['y'])
                if not (-1.67<=v<.22):continue
                # Remove complete paired window units when their sill crosses a jamb.
                # Their outside jambs can be over three metres away from the centre.
                lim={'C05N':(-2.62,3.62),'C09rear':(-3.62,2.80),'C10rear':(-1.78,2.30)}.get(tag)
                if lim and lim[0]<u<lim[1] and v>-.5 and dims.z<3.1 and max(dims.x,dims.y)<3 and k in (
                     'MAT_Glass_SemiRefl','MAT_Wall_WhiteGray','MAT_Window_DarkRecess','MAT_Mullion_Charcoal','P06_Low_E'):
                    moves[tag]['infill']+=1;return True
                if abs(u)>row['width']*.5+.27:continue
                if dims.z>4.6 or max(dims.x,dims.y)>4.41:continue
                if c.z+dims.z/2<row['z']-.05 or c.z-dims.z/2>row['z']+2.6:continue
                if k=='MAT_Wall_Cream' and 3.4<dims.z<4.3 and v<-.73:
                    if abs(u)>(row['width']-.46)/2:continue
                    # The opening now has two jambs and a load-spreading lintel instead.
                    moves[tag]['obstructing_post']+=1;return True
                if v<-.66 or dims.z>3.1 or abs(u)>row['width']*.5+.17:continue
                if k in ('MAT_Glass_SemiRefl','P06_Low_E','MAT_Window_DarkRecess','MAT_Mullion_Charcoal','MAT_Metal_DarkGray','MAT_Wall_WhiteGray','MAT_Glass_ArchDark','P06_Drapery','MAT_Metal_Stainless','MAT_Canopy_Sandstone'):
                    moves[tag]['infill']+=1;return True
            return False
        restrict(obj,clean)
    def align(k,c,d):
        if k=='MAT_Spandrel_Terracotta' and c.x>187.5 and -50<c.y<-45 and 5.5<c.z<5.6:
            moves['B02aE']['trim']+=1
            def move(p):p.x=187.15+(p.x-187.15)*.135
            return move
        return False
    restrict(get('B02a_Library'),align)
    # Recess the lower planting band too, clear of the handrail.
    def green(k,c,d):
        if k=='MAT_Shrub_Green' and c.x>187.15:
            def move(p):p.x-=.26;p.z+=.24
            return move
        return False
    restrict(get('P08_Stair_B02a_E'),green)
def bars(b,depth,span=2.06,hh=2.28,band=True):
    for j in [-1,1]:
        x=.127*j
        for z in [.79,1.39]:tube(b,(x,-depth+.014,z),(x,-depth-.079,z),.0125,ss,8)
        tube(b,(x,-depth-.078,.702),(x,-depth-.078,1.491),.0168,ss,12)
        w=span/2
        if band:
            b.box((w-.065,.011,.046),(j*w/2,-depth+.018,1.087),sand)
            b.box((w-.065,.012,.015),(j*w/2,-depth+.018,1.159),ss)
        for u in (w*j,0.) if j==1 else (w*j,):
            b.box((.055,.069,hh),(u,-depth+.014,hh/2+.013),black)
        b.box((w-.045,.045,.126),(j*w*.5,-depth+.014,.085),ss)
    b.box((span+.059,.069,.069),(0,-depth+.004,hh+.023),black)
def portal(b,d):
    x,y,z,r=[d[k] for k in ('x','y','z','r')];w=d['width'];h=d['height'];t=d['depth'];a=d['door']
    main=d['kind'];surround=stone if main=='stone' else cream if main=='dorm' else 'MAT_Accent_BlueGray'
    frame=.215 if main=='dorm' else .14
    with b.wing(x,y,r,z):
        # Recess with real, separated outer and inner panes, stone reveals, stainless hardware.
        b.box((w-.075,.039,h-.09),(0,-t+.116,h*.5),'MAT_Window_DarkRecess')
        for s in [-1,1]:
            u=s*(w-frame)/2
            b.box((frame,t+.14,h+.065),(u,-t/2+.014,h/2),surround)
            b.box((frame+.018,t+.163,.232),(u,-t/2+.014,.116),base)
        b.box((w+.045,t+.187,.17),(0,-t/2,h-.025),surround)
        thin=w-2*frame-.027;hh=min(h-.21,2.28)
        b.box((thin,.03,h-.16),(0,-t+.071,(h-.16)/2+.025),G)
        b.box((thin-.02,.012,h-.18),(0,-t+.016,(h-.16)/2+.025),L)
        for u in [-thin/2,thin/2,-a/2,0,a/2]:
            b.box((.048,.069,h-.135),(u,-t,h*.5-.038),black)
        b.box((thin+.06,.065,.068),(0,-t-.005,hh+.023),metal)
        if thin>a+1.25:
            for j in [-1,1]:
                x0=j*(thin+a)*.25
                b.box(((thin-a)*.5,.055,.14),(x0,-t-.005,.096),ss)
                b.box(((thin-a)*.5,.025,.035),(x0,-t-.024,1.09),sand)
        bars(b,t+.042,a,hh)
        b.box((thin+.09,.245,.042),(0,-t-.057,-.004),st)
        b.box((a+.16,.040,.019),(0,-t-.175,.018),ss)
        for j in [-1,1]:
            b.box((.084,.026,.233),(j*(w-frame)/2,-t-.07,1.22),metal)
        if d['canopy']:
            b.box((w+.42,1.42,.119),(0,-.708,h+.126),metal)
            b.box((w+.48,1.44,.068),(0,-.71,h+.205),st)
            for side in [-1,1]:
                u=side*(w/2-.26)
                tube(b,(u,-.15,h-.33),(u,-1.08,h+.075),.031,ss,10)
def original_glazing():
    # Preserve the glass and mullions in the existing glazed halls. Give the access leaves
    # a readable pair of metal stiles, pulls and a contrast band.
    out=[]
    for key,q in build.items():
        if not key.startswith('A'):continue
        r=q['rotation_z']
        for side in [-1,1]:
            if key=='A01':x,y=28.,(-32.33 if side<0 else -5.70)
            else:
                k=8.297 if key=='A02' else 7.796
                x,y=origin(q['x'],q['y'],r,0,side*k)
            out.append((key+('S' if side<0 else 'N'),x,y,r if side<0 else r+180,q['base_z']+.18,2.10,2.19))
    out+= [('LibraryN',154.,-6.543,180,6.70,2.23,2.25),('AdminS',149.5,-72.88,0,6.09,2.03,2.27),
           ('CanteenS',-227.,-102.56,0,4.01,2.42,2.39),
           ('B03S',441.01,-169.48,15,4.08,1.95,2.14),
           ('B04S1',534.21,-139.39,20,8.49,1.9,2.18),('B04S2',538.12,-137.98,20,8.49,1.92,2.18),
           ('B03W',413.29,-86.5,-90,3.883,2.03,2.23)]
    b=BuildingBM()
    for k,x,y,r,z,w,h in out:
        with b.wing(x,y,r,z):
            bars(b,.037,w,h)
            b.box((w-.052,.01,h-.08),(0,.004,h*.5+.017),L)
            length=.163 if k.startswith(('B03','B04')) else .3
            for j in (-w/2,w/2):b.box((.053,length,h+.023),(j,length/2-.021,h/2+.012),black)
            b.box((w+.054,length,.044),(0,length/2-.021,h+.034),metal)
            b.box((w+.054,length,.039),(0,length/2-.021,.025),st)
    publish_mesh(b,'P08_Glazed_Leaves')
    return out
def main():
    check=sha(B.filepath)
    assert check==read(H/'01_before_doors/checksums.json')['original'].lower()
    list_entries();clear_bays()
    from canteen8 import canteen
    canteen()
    for k,row in entries.items():
        bb=BuildingBM();portal(bb,row);publish_mesh(bb,'P08_Entrance_'+k,'P08 • Entrances')
    leaves=original_glazing()
    log('openings',len(entries),'existing glazed bays',len(leaves),dict(moves))
    assert moves['B02aE']['trim']==1
    save(D/'doors.json',dict(entries=entries,updated=moves,glazing=leaves))
    if 'test' not in args():write_file('campus_phase08_entrances',dict(seed=check,entries=len(entries),glazed_bays=len(leaves)))
if __name__=='__main__':main()