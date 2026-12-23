"""Selective revision of the lake-facing side of Duxing Lou. Retain shell, doorways, camera, building pivot.
Heights in the common Blender datum. The profile is fitted between actual landing positions.
"""
from kit10 import *
from plant10 import shrub,hedge
G='Duxing west'
K='B03_Training_West'
def bend(y):
    # Each segment interpolates with zero end slope at the stair and both turrets.
    if y>=-75.69:return -4.382*min(1.,(y+75.69)/11.69)**2.15
    if y>=-79.78:return 0.
    if y>=-97.4:return -.66*sin(pi*(y+79.78)/17.62)**2
    if y>=-134.0:return -2.41*(1-cos(pi*(y+97.4)/36.6))*.5
    return -2.41+2.41*(1-cos(pi*min(1.,(-134-y)/26)))*.5
def arcdeck():
    o=B.objects[K]
    assert len(o.data.vertices)==70325 and len(B.objects['P065_'+K].data.vertices)==27441
    import gable10
    def swing(bm,o):
        gable10.relief(bm,o)
        for i in range(3336):
            v=bm.verts[i]
            assert -33.51<v.co.x<-32.69
            v.co.x+=bend(v.co.y-113)
    # Remove the straight slab, posts and one remnant of the old tower. Keep the 16 open arches.
    replace_part(K,[*range(3336,6296),*range(6432,6440),*gable10.retire],swing)
    # Change only the long rail and the east rail of the central lightwell, preserving its other three walls.
    replace_part('P065_'+K,[*range(664,672),*range(1872,2264)])
    slab=Batch('Duxing_Deck',G);goldline=Batch('Duxing_Arcade',G);rail=Batch('Duxing_Railing',G)
    ys=[-160+j*.25 for j in range(385)]
    def strip(z1,z2,left,right,ma,back=False):
        rings=[]
        for y in ys:
            x=404.52+bend(y)
            rings.append([V((u,y,z))for u,z in [(x+left,z1),(x+left,z2),(right if back else x+right,z2),(right if back else x+right,z1)]])
        slab.loft(rings,ma)
    strip(8.017,8.224,-.037,409.483,cream,True)
    strip(8.22,8.236,.077,408.62,concrete,True)
    strip(8.032,8.176,-.064,.078,white)
    strip(7.957,8.025,-.019,.091,brick)
    for start,end in [(-160.,-79.759),(-75.701,-64.)]:
        pts=np.linspace(start,end,1+ceil((end-start)/.194))
        for j,y in enumerate(pts):
            x=404.732+bend(y)
            thick=.063 if j%10==0 else .032
            rail.box((x,y,8.702),(thick,thick,.984),dark)
        for h,t in [(8.373,.026),(9.068,.026),(9.197,.044)]:
            rail.path([(404.732+bend(y),y,h)for y in pts],t,dark,8)
    # Cream pilasters with red mouldings; bases reach the existing support, including sloping grass sections.
    for i in range(17):
        y=-160+6*i
        if i in (0,16):continue
        x=404.52+bend(y);a=-atan2(bend(y+.05)-bend(y-.05),.10);r=Rz(a)
        goldline.box((x+.024,y,4.017),(.196,.555,4.75),'wall_white_gray',r)
        for z,depth,width,h,ma in [(6.025,.22,.62,.101,brick),(6.152,.253,.716,.15,white),(6.273,.262,.79,.087,brick),(6.356,.267,.799,.076,white)]:
            goldline.box((x+.023,y,z),(depth,width,h),ma,r)
        goldline.box((x+.043,y,7.196),(.106,.162,1.56),brick,r)
    # Stair stringers retain the original tread geometry; the top rail now opens to the landing.
    for side in (-1,1):
        for z,wide,ma in [(3.77,.171,cream),(3.67,.097,stone)]:
            goldline.beam((396.64,-77.73+side*2.029,z),(404.663,-77.73+side*2.029,z+4.404),.119,wide,ma)
    for obj in (slab,rail,goldline):obj.finish()
def lightwell():
    b=Batch('Duxing_WellSteps',G);r=Batch('Duxing_WellGuard',G)
    # Landing opens at x=424 on the east. Leave the existing lower through-passage at y=-112.54.
    y0=-111.008;wid=1.727
    for z,w,t,ma in [(8.44,.261,.47,'wall_white_gray'),(9.6,.079,.089,dark),(8.731,.062,.064,dark)]:
        lo,hi=-119.638,-111.937;r.box((424.05,(lo+hi)/2,z),(w,hi-lo,t),ma)
    for y in np.linspace(-119.6,-111.96,37):r.box((424.05,y,9.09),(.042,.042,1.057),dark)
    rise=(8.24-4.015)/26
    x=424.-(24*.301+1.127);start=x
    pts=[]
    for j in range(25):
        d=1.127 if j==12 else .301
        h=4.015+(j+1)*rise
        b.box((x+d/2,y0,(4.+h)/2-.015),(d+.003,wid,h-4.-.003),stone)
        b.box((x+d/2-.008,y0,h-.023),(d+.017,wid+.019,.046),concrete)
        for dx in (.039,.067):b.box((x+dx,y0,h+.0002),(.008,wid-.066,.0016),basegray)
        pts.append((x,h));x+=d
    assert abs(x-424)<.002
    pts.append((424,8.24))
    for side in (-1,1):
        y=y0+side*(wid/2-.076)
        for j,(x,z) in enumerate(pts):
            r.box((x+.029,y,z+.485),(.041,.046,1.049),dark)
        for offset,w in [(.343,.021),(.73,.021),(1.011,.042)]:
            # Horizontal landing joins both inclined runs.
            raw=[(pts[0][0]-.192,y,pts[0][1]+offset),(pts[0][0],y,pts[0][1]+offset),
                 (pts[12][0],y,pts[12][1]+offset),(pts[13][0]-.301,y,pts[12][1]+offset),
                 (424,y,8.24+offset),(424.25,y,8.24+offset)]
            r.path(raw,w,dark,10)
    b.finish(.003);r.finish()
    # Narrow planted strip at the south wall as in the aerial view, out of the through path.
    g=Batch('Duxing_WellGreen',G);rng=random.Random(671)
    hedge(g,(414.14,-119.026,4.012),(423.402,-119.026,4.012),.721,.661,olive,rng,.352,69)
    g.finish()
    return dict(bottom=4.015,top=8.24,west_edge=start,run_width=wid,rise=rise,risers=26,landing=1.127)
def archhead(g,center,u,w,bottom,top,rise,d,m):
    # Solid spandrel with a curved opening and a recessed soffit.
    a=V(center);v=V(u);n=v.cross(Z)
    def p(x,y,z):return a+v*x+n*y+Z*z
    for j in range(22):
        q1,q2=[pi*(j+k)/22 for k in (0,1)]
        x0,x1=[-w*.5*cos(t)for t in (q1,q2)]
        h0,h1=[bottom+rise*sin(t)for t in (q1,q2)]
        for l,r,ma,d1 in [(0,.091,white,d+.064),(.091,None,m,d)]:
            a0=h0+l;b0=h1+l
            a1=h0+r if r is not None else top;b1=h1+r if r is not None else top
            f=[p(x,y,z)for y in (-d1/2,d1/2)for x,z in ((x0,a0),(x1,b0),(x1,b1),(x0,a1))]
            g.add(f,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],ma)
def loggia():
    # Companion to the taller, glazed north turret. The south one terminates in an open parapet.
    o=V((407.03,-134.,0));b=Batch('Duxing_SouthLoggia',G,o)
    g=Batch('Duxing_SouthRails',G,o)
    r=3.281
    for z in [8.272,11.896,15.543,19.187]:
        b.tube((0,0,z-.171),(0,0,z),r+.136,cream,8,sm=False,ang=pi/8)
    for j in range(4):
        a=pi*.625+j*pi/4
        p=radial(a)*r
        b.box(p+Z*13.648,(.42,.42,10.946),white,Rz(a))
        b.box(p+Z*17.624,(.486,.486,.129),brick,Rz(a))
    for j in range(3):
        a=(.75+j*.25)*pi;d=radial(a);u=tangent(a)
        c=d*(r*cos(pi/8));m=Rz(a+pi/2)
        for z in [8.248,11.89,15.54]:
            b.box(c+Z*(z+.256),(2.51,.22,.587),'spandrel_terracotta',m)
            g.box(c+Z*(z+.99),(2.44,.067,.061),dark,m)
            for x in np.linspace(-1.05,1.05,13):
                g.box(c+u*x+Z*(z+.738),(.026,.032,.553),dark,m)
        archhead(b,c,u,2.261,17.678,19.12,.71,.27,'wall_white_gray')
        b.box(c+Z*19.34,(2.61,.198,.252),cream,m)
        for z in [19.556,20.074]:
            g.box(c+Z*z,(2.57,.062,.069),dark,m)
        for x in np.linspace(-1.25,1.25,15):g.box(c+u*x+Z*19.754,(.03,.03,.699),dark,m)
    for side in (-1,1):
        for z in [8.265,11.895,15.546,19.216]:
            b.box((-.337,side*3.061,z+.157),(1.747,.173,.341),cream)
            g.box((-.337,side*3.061,z+.912),(1.77,.063,.064),dark)
            for x in np.linspace(-1.18,.498,11):g.box((x,side*3.061,z+.617),(.029,.029,.63),dark)
    b.finish(.008);g.finish()
def make():
    arcdeck();well=lightwell();loggia()
    import gable10
    return dict(gables=gable10.make(),source=['04','20','31','s_3623736'],bays=16,points=[[y,bend(y)]for y in np.arange(-160,-63,1)],
        lightwell=well,south_loggia=[407.03,-134.,8.24],original_external_steps=25)