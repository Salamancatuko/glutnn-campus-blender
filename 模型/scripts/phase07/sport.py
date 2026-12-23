"""Sport court details. Dimensions fit the orthophoto footprints, with s_3623727 palette."""
from stage import *
white='track_white';red='court_terracotta';black='metal_dark_gray'
def tube(b,p,q,rad,k,edges=7):
    p=V(p);q=V(q);delta=q-p;rot=delta.to_track_quat('Z','Y')
    ring=[rot@V((math.cos(math.tau*i/edges)*rad,math.sin(math.tau*i/edges)*rad,0)) for i in range(edges)]
    i=b.mat_idx(k);a=[b._new_vert(p+r) for r in ring];c=[b._new_vert(q+r) for r in ring]
    b._make_face(tuple(reversed(a)),i);b._make_face(tuple(c),i)
    for j in range(edges):b._make_face((a[j-1],a[j],c[j],c[j-1]),i)
def slab(b,w,h,material=red):
    b.box((w,h,.33),(0,0,-.105),material)
def stripe(b,x,y,w,h,z=.086,k=white):
    b.box((w,h,.006),(x,y,z),k)
def outline(b,x,y,w,h,f=.065,z=.086,k=white):
    for i in (-1,1):
        stripe(b,x+i*w/2,y,f,h+f,z,k)
        stripe(b,x,y+i*h/2,w-f,f,z,k)
def hoop(b):
    # Standard height goal, painted steel frame and a net of individual tapered cords.
    green='court_green'
    b.box((.36,.52,.105),(0,14.54,.117),black)
    tube(b,(0,14.54,.1),(0,14.54,3.6),.099,green,10)
    for x in (-.39,.39):
        tube(b,(0,14.54,2.84),(x,12.63,3.38),.043,green)
        tube(b,(0,14.54,3.55),(x,12.63,3.96),.038,green)
    tube(b,(0,14.53,3.46),(0,12.66,3.53),.084,green)
    b.box((1.77,.04,1.027),(0,12.63,3.535),'glass_semi_refl')
    for x in (-.9,.9):b.box((.054,.092,1.08),(x,12.63,3.54),green)
    for z in (3.0,4.067):b.box((1.84,.092,.067),(0,12.63,z),green)
    for x in (-.296,.296):b.box((.034,.035,.46),(x,12.595,3.37),white)
    for z in (3.14,3.6):b.box((.62,.035,.032),(0,12.595,z),white)
    with b.wing(0,12.27,0,3.135):
        b.arc_tier(.214,.237,0,360,24,-.012,.012,'accent_orange')
        b.box((.13,.19,.045),(0,.29,-.018),'accent_orange')
        for j in range(10):
            a=j*math.tau/10
            for skew in (-.39,.39):
                tube(b,(.22*math.cos(a),.22*math.sin(a),0),(.135*math.cos(a+skew),.135*math.sin(a+skew),-.386),.0056,white,4)
        b.arc_tier(.128,.138,0,360,12,-.38,-.369,white)
def basketball(b):
    b.box((14.72,27.82,.022),(0,0,.068),'court_green')
    outline(b,0,0,14.12,27.3)
    stripe(b,0,0,14.06,.061)
    with b.wing():
        b.arc_tier(.03,1.775,0,360,40,.077,.083,red)
        b.arc_tier(1.772,1.836,0,360,40,.083,.09,white)
    for ang in (0,180):
        with b.wing(rot_z_deg=ang):
            stripe(b,0,10.76,4.8,5.76,.081,red)
            for x in (-2.42,2.42):
                stripe(b,x,10.76,.065,5.74)
                for t in [9.6,10.45,11.32,12.2]:
                    stripe(b,x*1.05,t,.22,.056)
            stripe(b,0,7.876,4.86,.064)
            with b.wing(0,7.876):
                b.arc_tier(1.768,1.826,180,360,32,.083,.09,white)
                for i in range(9):b.arc_tier(1.768,1.826,20*i,20*i+11,3,.083,.09,white)
            with b.wing(0,12.27):
                b.arc_tier(1.22,1.28,180,360,20,.083,.09,white)
                b.arc_tier(6.64,6.705,195.,345.,52,.083,.09,white)
            for x in (-6.445,6.445):stripe(b,x,12.095,.065,3.12)
            hoop(b)
def bleachers(b,length):
    # Three blue courses separated by a brick-coloured access aisle, backed with clipped hedging.
    for s in (-1,1):
        run=(length-1.68)/2.
        for j in range(3):
            z=.37*(j+1)+.065
            b.box((run,.69,z+1.68),(s*(run*.5+.84),.679*j,(z-1.68)*.5),'stand_blue')
            b.box((run,.115,.04),(s*(run*.5+.84),.679*j-.287,z+.018),'stand_blue')
        b.box((run,.48,1.06),(s*(run*.5+.84),1.83,1.27),'stand_blue')
    for i in range(7):
        z=.065+(i+1)*.186
        b.box((1.698,.34,z+1.75),(0,-.17+i*.333,(z-1.75)/2),red)
    b.box((length,1.,2.32),(0,2.48,.26),'stone_base_gray')
    for j in range(int(length/1.4)):
        step=length/int(length/1.4)
        b.box((step+.024,1.11,1.06+.06*math.sin(j*1.5)),(-length*.5+step*(j+.5),2.47,1.985+.018*math.cos(j)),'shrub_green')
def net(b,tennis=True):
    h=1.1 if tennis else 2.43;span=12.7 if tennis else 10.22;dip=.167 if tennis else .064
    for s in (-1,1):
        tube(b,(s*span/2,0,.065),(s*span/2,0,h+.17),.047,black if tennis else 'stand_blue')
        b.box((.24,.24,.12),(s*span/2,0,.119),black)
    for i in range(10):
        z=h+.067-i*.11
        for j in range(-3,3):
            x=j*span/6
            tube(b,(x,0,z-dip*(1.-(j/3)**2)),(x+span/6,0,z-dip*(1.-((j+1)/3)**2)),.021 if i==0 else .0065,white if i==0 else black,4)
    for x in np.arange(-span*.5,span*.5,.155):
        z=h+.067-dip*(1.-(x*2/span)**2)
        b.box((.009,.009,.986),(x,0,z-.49),black)
def tennis(b):
    b.box((12.93,26.12,.022),(0,0,.068),'court_sport')
    outline(b,0,0,10.97,23.77,.064)
    for s in (-1,1):
        stripe(b,4.115*s,0,.056,23.77)
        stripe(b,0,6.40*s,8.23,.056)
        stripe(b,0,11.78*s,.056,.19)
    stripe(b,0,0,.056,12.8)
    net(b,True)
def volleyball(b):
    b.box((11.,20.4,.022),(0,0,.068),'court_green')
    outline(b,0,0,9.,18.)
    for i in (-1,0,1):stripe(b,0,i*3,8.96,.064)
    net(b,False)
def fence(b,w,h):
    # Ball stop around the tennis perimeter, with one two-metre pedestrian gateway.
    for j in range(4):
        side=w if j%2==0 else h
        with b.wing(rot_z_deg=90*j):
            y=(h if j%2==0 else w)*.5-.22
            for x0,x1 in ([(-side/2+.22,-1.14),(1.14,side/2-.22)] if j==2 else [(-side/2+.22,side/2-.22)]):
                for i in range(18):
                    z=.18+i*.192
                    b.box((x1-x0,.050 if i in (0,17) else .011,.052 if i in (0,17) else .011),((x1+x0)*.5,y,z),black)
                for x in np.linspace(x0,x1,1+int((x1-x0)/.181)):
                    b.box((.012,.012,3.26),(x,y,1.81),black)
                for x in np.linspace(x0,x1,1+int(np.ceil((x1-x0)/3.6))):
                    b.box((.095,.095,3.55),(x,y,1.8),'court_green')
def sports():
    b=BuildingBM()
    for x,y,w,a,z in [(-252.13,49.83,32.10,-.62,8.65),(-213.4,55.3,32.7,-1.30,9.20)]:
        with b.wing(x,y,a,z):
            slab(b,w,60.)
            for xx in (-w*.25,w*.25):
                for yy in (-15.,15.):
                    with b.wing(xx,yy):basketball(b)
            s=-1 if x<-240 else 1
            for yy in (-15.,15.):
                with b.wing(s*(w*.5+.34),yy,-90*s):bleachers(b,28.95)
    with b.wing(-232.30,117.95,.9,11.45):
        slab(b,60.,57.4)
        for x in [-18.,0,18.]:
            with b.wing(x,-12.55):basketball(b)
        for x in [-17.2,0,17.2]:
            with b.wing(x,16.25):volleyball(b)
    with b.wing(17.872,209.693,37.68736,22.27):
        slab(b,68.25,34.65,'court_green')
        for x in (-25.35,-8.45,8.45,25.35):
            with b.wing(x,0.):tennis(b)
        fence(b,68.23,34.63)
    # Light hardstanding at L01. No sport-specific net or colour invented.
    with b.wing(63.392,288.423,-8.88973,25.79):
        slab(b,56.46,67.19,'concrete_plaza')
        for x in range(-4,5):stripe(b,x*5.64,0,.012,67.15,.061,'stone_base_gray')
        for y in np.arange(-28,29,5.60):stripe(b,0,y,56.4,.012,.062,'stone_base_gray')
        outline(b,0,0,54.2,64.92,.16,.069,'sidewalk_curb')
    finish(b,'Env_Sports_Courts')
