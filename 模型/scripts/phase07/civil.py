"""P07/B street and campus detail. Use material keys from the packed master exclusively."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
from sport import tube,sports
check('campus_phase07_ground')
assert sha(B.filepath)==read(M/'backups/phase07/02_before_civil/checksums.json')['original'].lower()
con='concrete_plaza';stone='stone_ashlar_gray';dark='metal_dark_gray';ss='metal_stainless';sand='canopy_sandstone'
def stairs(b,f):
    w=f['width'];r=f['plinth'];land=f['landing'];div=f['divide']
    n=f['n'];count=f['count']
    dy=(f['y1']-f['y0']-land*(count-1))/count
    dz=(f['z1']-f['z0'])/count
    run=dy/n;rise=dz/n
    assert min(run,rise)>.115
    primary=f['name'] in ('Qizhi_library','Stadium_canteen','Qizhi_south','Gym','Xiuya_north','Xiuya_mid')
    with b.wing(0,0,{'N':0.,'W':90.,'E':-90.}[f['axis']]):
        with b.wing(f['x'],f['y0'],0,f['z0']):
            def rail(x,y0,z0,y1,z1):
                m=math.ceil((y1-y0)/1.45)
                for j in range(m):
                    u=j/m;y=y0+(y1-y0)*u;z=z0+(z1-z0)*u
                    tube(b,(x,y,z+.08),(x,y,z+.99),.032,dark)
                tube(b,(x,y0,z0+.99),(x,y1,z1+.99),.038,ss,9)
                tube(b,(x,y0,z0+.54),(x,y1,z1+.54),.018,dark,6)
            for j in range(count):
                y=j*(dy+land);z=j*dz
                for i in range(n):
                    cy=y+(i+.5)*run;top=z+(i+1)*rise
                    b.box((w+.04,run+.004,.74),(0,cy,top-.37),con if i%2 or not primary else 'sidewalk_curb')
                    b.box((w,.049,.027),(0,cy-.5*run+.024,top+.001),stone)
                    for sign in (-1.,1.):
                        x=sign*(w+r)*.5
                        b.box((r+.012,run+.004,1.35),(x,cy,top-.52),stone)
                        b.box((r+.055,run+.004,.05),(x,cy,top+.164),con)
                if div:
                    ell=math.hypot(dy,dz)
                    rot=math.degrees(math.atan2(dz,dy))
                    for width,h,dk,mat in [(div,.58,-.133,stone),(div-.08,.068,.194,sand),(div*.66,.032,.246,'stone_base_gray')]:
                        b.box((width,ell+.022,h),(0,y+.5*dy,z+.5*dz+dk),mat,rot_x_deg=rot)
                for s in (-1,1):
                    rx=s*(w+r)*.5
                    rail(rx,y,z+rise*.56,y+dy,z+dz+rise*.56)
                    if j==count-1:tube(b,(rx,y+dy,z+dz+.14),(rx,y+dy,z+dz+rise*.56+.99),.033,dark)
                    if div>.48:rail(s*(div*.5-.055),y,z+.12,y+dy,z+dz+.12)
                if j<count-1:
                    cy=y+dy+land*.5
                    b.box((w+.04,land+.005,.83),(0,cy,z+dz-.415),con)
                    b.box((w+.018,.08,.024),(0,cy+.23*land,z+dz),stone)
                    for s in (-1,1):
                        rx=s*(w+r)*.5
                        b.box((r+.018,land+.006,1.39),(rx,cy,z+dz-.51),stone)
                        b.box((r+.067,land+.006,.044),(rx,cy,z+dz+.168),con)
                        rail(rx,y+dy,z+dz+rise*.56,y+dy+land,z+dz+rise*.56)
                    if div>.48:
                        b.box((div,land+.038,.57),(0,cy,z+dz-.041),sand)
                        for s in (-1,1):rail(s*(div*.5-.055),y+dy,z+dz+.12,y+dy+land,z+dz+.12)
            # Small flush transition tread at the first riser.
            b.box((w,.23,.47),(0,-.104,-.232),con)
def run_stairs():
    b=BuildingBM()
    for f in read(D/'flight_data.json'):stairs(b,f)
    finish(b,'Env_Pad_Stairs')
def retaining(ground):
    b=BuildingBM()
    def run(a,c,z,w=.41,drop=2.9,bar=False,mat=stone):
        dx=c[0]-a[0];dy=c[1]-a[1];L=math.hypot(dx,dy)
        top=z if isinstance(z,tuple) else (z,z)
        with b.wing(a[0],a[1],math.degrees(math.atan2(dy,dx)),top[0]):
            count=int(math.ceil(L/2.));run=L/count
            slope=(top[1]-top[0])/L
            angle=-math.degrees(math.atan(slope))
            for j in range(count):
                x=run*(j+.5);h=x*slope
                b.box((run*math.hypot(1,slope)+.014,w,drop),(x,0,h-drop*.5-.058),mat,rot_y_deg=angle)
                b.box((run*math.hypot(1,slope)-.007,w+.072,.084),(x,0,h-.019),con,rot_y_deg=angle)
                if bar:
                    if j==0:tube(b,(0,0,0),(0,0,1.),.036,dark)
                    x1=x+.5*run;x0=x-.5*run
                    tube(b,(x1,0,x1*slope),(x1,0,x1*slope+1.),.036,dark)
                    for ht in (.47,1.):tube(b,(x0,0,x0*slope+ht),(x1,0,x1*slope+ht),.029 if ht<.5 else .04,ss)
    # D04 sits below the apron, and the two north residence wings share an abutting rear wall.
    run((-159.,-192.46),(-63.,-192.46),.27,.46,2.9,True)
    run((79.48,97.95),(94.43,97.95),22.13,.8,4.25,False)
    for x0,x1 in [(17.6,40.9),(47.2,79.6)]:run((x0,96.65),(x1,96.65),22.18,.45,3.4,True)
    for x0,x1 in [(23.,57.7),(64.2,79.3)]:run((x0,130.5),(x1,130.5),25.59,.49,4.1,True)
    for x0,x1 in [(-262.2,-250.45),(-245.56,-215.55),(-210.46,-201.95)]:
        run((x0,89.24+.0157*(x0+232.3)),(x1,89.24+.0157*(x1+232.3)),11.59,.42,3.65,True)
    run((-235.54,20.26),(-234.95,79.45),8.78,.30,1.46)
    run((-230.72,25.84),(-229.36,85.0),9.31,.30,1.51)
    run((-263.45,146.13),(-202.5,147.12),11.64,.51,2.72,True)
    run((30.04,260.1),(40.3,326.5),25.99,.43,3.0,True)
    run((40.38,326.5),(97.0,317.64),26.09,.42,3.1)
    run((97.,317.64),(86.42,250.77),26.,.42,3.2)
    # Coping at the raised upper landing and balustrades where the entry concourse is over the bank.
    run((75.63,-14.55),(75.63,-7.65),11.01,.37,2.44,True)
    run((92.97,-14.55),(92.97,-7.65),10.86,.37,2.44,True)
    run((115.8,-6.99),(115.8,-1.47),6.21,.32,3.98,True)
    run((192.26,-6.99),(192.26,-1.47),6.21,.32,3.98,True)
    for x0,x1 in [(-165.,-135.3),(-126.7,-93.)]:run((x0,107.18),(x1,107.18),13.61,.42,3.28,True)
    # Front stone abutments flank the gym steps, with small bushes on either side.
    for x0,x1 in [(-163.,-142.65),(-117.35,-96.)]:run((x0,51.25),(x1,51.25),11.03,.5,2.12)
    finish(b,'P07_Retaining_Stone')
def draped_brick(b,ground,x,y,ang,w,d,z,thick,key):
    # World-space vertex draping keeps even fine expansion gaps flush on a changing grade.
    with b.wing(x,y,ang):
        i=b.mat_idx(key)
        uv=[(-w*.5,-d*.5),(w*.5,-d*.5),(w*.5,d*.5),(-w*.5,d*.5)]
        hh=[]
        for a,c in uv:
            p=b.xform@V((a,c,0.));hh.append(hit(ground,p.x,p.y)+z)
        upper=[b._new_vert((a,c,h)) for (a,c),h in zip(uv,hh)]
        lower=[b._new_vert((a,c,h-thick)) for (a,c),h in zip(uv,hh)]
        b._make_face(tuple(upper),i);b._make_face(tuple(reversed(lower)),i)
        for j in range(4):b._make_face((lower[j-1],lower[j],upper[j],upper[j-1]),i)
def markings(ground):
    m=np.load(D/'markings.npz')
    for key in m.files:
        if key.endswith('__tri'):continue
        surface(key,m[key],m[key+'__tri'])
    t=read(D/'traffic.json')
    b=BuildingBM()
    for x,y,ang,w in t['humps']:
        w-=.61
        n=int(w/.36)
        with b.wing(x,y,ang):
            for i in range(n):
                mat=b.mat_idx('road_yellow_line' if i%2==0 else dark)
                rows=[]
                for j in range(2):
                    v0=(i+j)*w/n-w*.5
                    row=[]
                    for a in range(9):
                        u=(a-4)*.077
                        pt=b.xform@V((u,v0,0.))
                        h=.053+.063*math.sin(a*math.pi/8)**1.27
                        row.append(b._new_vert((u,v0,hit(ground,pt.x,pt.y)+h)))
                    rows.append(row)
                for j in range(8):b._make_face((rows[0][j],rows[0][j+1],rows[1][j+1],rows[1][j]),mat)
                # At the ends only, terminate the last rubber module with a flat cap.
                if i in (0,n-1):
                    row=rows[0 if i==0 else 1]
                    b._make_face(tuple(row),mat)
    o=finish(b,'Env_SpeedHumps')
    for p in o.data.polygons:
        if p.normal.z<-.25:p.flip()
    o.data.update()
    b=BuildingBM()
    for x,y,a,grate in read(D/'pavers.json'):
        ang=math.radians(a)
        for j in (-1,0,1):
            u=j*.82/3.;px=x+u*math.cos(ang);py=y+u*math.sin(ang)
            draped_brick(b,ground,px,py,a,.262,1.315,.168,.074,con)
        if grate:
            px=x-.454*math.sin(ang);py=y+.454*math.cos(ang)
            draped_brick(b,ground,px,py,a,.782,.323,.177,.038,dark)
            for j in range(-6,7):
                px1=px+j*.056*math.cos(ang);py1=py+j*.056*math.sin(ang)
                draped_brick(b,ground,px1,py1,a,.019,.273,.193,.023,ss)
    finish(b,'P06_Pavers_Drainage')
    return dict(crosswalks=len(t['zebra']),speed_humps=len(t['humps']))
sports()
run_stairs()
C.view_layer.update()
ground=collider([ter])
retaining(ground)
traffic=markings(ground)
checkpoint('campus_phase07_civil',dict(traffic=traffic,court_sport=dict(basketball=11,volleyball=3,tennis=4,unmarked=1),
    stairways=len(read(D/'flight_data.json'))))
