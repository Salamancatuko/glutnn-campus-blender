"""Lake-facing gable ends on Duxing Lou. Calibrated against #20 and the side view
in s_3623712/l. Keep eaves, pitched roofs, side frames and the existing entrance paving.
"""
from kit10 import *
G='Duxing west'
# End-centres in P09, original local azimuth, original wall beam vertex group.
ends=[('North',(399.02133,-56.27852,0.),-2.,(6504,6512)),('South',(407.12445,-170.54102,0.),15.,(52086,52094))]
retire=[*range(7880,8040),*range(17816,18832),*range(53382,53542),*range(62806,63822)]
def relief(bm,o):
    inv=o.matrix_world.inverted()
    for title,xyz,angle,shell in ends:
        rot=Rz(radians(angle))
        for i in shell:
            for j in (0,2,4,6):
                v=bm.verts[i+j];q=rot.transposed()@(o.matrix_world@v.co-V(xyz))
                assert abs(q.x)<.003 and abs(abs(q.y)-7.50)<.003,(title,i,j,list(q))
                v.co+=inv.to_3x3()@(rot@V((1.37,0,0)))
def make():
    from training10 import archhead
    # P06 insulated glass and mullions follow the replaced flat windows. Do not remove the original tile drip.
    t=replace_part('P06_Trim_B03_Training_West',[*range(2048,2236),*range(12926,14088),*range(66234,66326),
                                                   *range(51790,52026),*range(62000,63064)])
    for title,xyz,angle,_ in ends:
        part='Duxing_'+title+'_'
        R=Rz(radians(angle));q=Batch(part+'Front',G,xyz,R);g=Batch(part+'Recess',G,xyz,R);u=Batch(part+'Glass',G,xyz,R)
        red='spandrel_terracotta';paint='wall_white_gray';black='MAT_Mullion_Charcoal'
        def wall(y,w,z1,z2,front,back,ma):
            q.box(((front+back)*.5,y,(z1+z2)*.5),(back-front,w,z2-z1),ma)
        # Lower three bays are deeply shaded behind a single stone-trimmed arch.
        for s in (-1,1):
            wall(s*6.218,2.564,3.846,15.244,-.141,1.381,cream)
            wall(s*3.704,2.465,3.845,14.686,-.513,1.385,red)
            for z in (5.939,9.159,12.299):
                wall(s*3.616,.521,z-.686,z+.68,-.567,-.49,cream)
            wall(s*4.994,.256,3.852,14.751,-.41,.122,white)
            for z in (7.493,11.188,14.91,18.39):
                wall(s*6.22,2.566,z,z+.121,-.201,-.111,paint)
            # Narrow outer ventilation slots on each side of the recessed gallery.
            for z in (4.66,8.19,11.87,15.65):
                wall(s*6.067,.235,z,z+1.939,-.17,-.132,'MAT_Window_DarkRecess')
        archhead(q,(.398,0,0),-Y,4.948,11.619,14.687,1.429,1.823,red)
        wall(.0,.42,12.85,13.519,-.69,-.451,cream)
        wall(0,10.394,14.686,14.85,-.618,.977,paint)
        wall(0,10.558,14.839,15.044,-.751,1.374,cream)
        wall(0,10.682,15.043,15.135,-.81,1.38,stone)
        # Upper open rectangular and round-headed loggias and side galleries.
        for side in (-1,1):
            wall(side*4.793,5.415,15.121,18.436,-.12,1.38,cream)
            wall(side*3.538,2.90,18.412,22.24,-.133,1.38,cream)
            wall(side*7.282,.366,18.41,22.24,.02,1.38,paint)
            wall(side*6.22,2.566,18.412,18.827,-.174,1.38,cream)
            wall(side*6.22,2.566,21.769,22.24,-.174,1.38,cream)
        wall(0,15.012,18.384,18.565,-.19,1.376,paint)
        wall(0,10.021,18.553,18.971,-.227,1.377,cream)
        archhead(q,(.538,0,0),-Y,4.189,20.486,22.241,1.396,1.34,cream)
        band=[V((-.22,2.097*cos(t*pi/44),20.486+1.423*sin(t*pi/44)))for t in range(45)]
        q.path(band,.103,red,10)
        wall(0,4.394,20.416,20.549,-.31,-.064,red)
        # Rendering layers on the recessed wall: dark lining, reflective glazing, low-e pane and mullions.
        for j,(z0,z1,ymax,x0) in enumerate([(3.866,7.44,2.47,-.197),(7.44,11.15,2.47,-.197),(11.15,13.11,2.47,-.197),(15.133,18.39,2.08,-.033),(18.95,21.931,2.08,-.07)]):
            h=z1-z0;mid=(z1+z0)*.5;wide=ymax*2
            g.box((1.34,0,mid),(.078,wide,h),'MAT_Window_DarkRecess')
            u.box((1.267,0,mid),(.058,wide-.12,h-.151),'MAT_Glass_SemiRefl')
            u.box((1.214,0,mid),(.018,wide-.174,h-.182),'P06_Low_E')
            for y in np.linspace(-ymax+.06,ymax-.06,6):u.box((1.177,y,mid),(.092,.053,h-.05),black)
            for z in [z0+.065,z1-.649,z1-.061]:u.box((1.164,0,z),(.099,wide,.065),black)
            g.box(((x0+1.351)*.5,0,z0+.063),(1.351-x0,wide,.132),stone)
            if j in [0,1,2]:
                g.box((x0+.139,0,z0+.32),(.328,wide,.494),cream)
                g.box((x0+.139,0,z0+.583),(.363,wide+.02,.093),paint)
            start=z0+(.59 if j<3 else .118)
            g.box((x0,0,z0+1.072),(.072,wide,.073),dark)
            for y in np.linspace(-ymax+.077,ymax-.077,29):
                g.box((x0,y,(start+z0+1.054)*.5),(.032,.035,z0+1.054-start),dark)
        for s in [-1,1]:
            y=6.032*s
            g.box((.985,y,20.266),(.095,2.123,2.946),'MAT_Window_DarkRecess')
            g.box((-.036,y,19.82),(.06,2.153,.058),dark)
            for w in np.linspace(-.992,.992,16):
                g.box((-.036,y+w,19.322),(.034,.033,1.),dark)
        q.finish(.006);g.finish(.0035);u.finish(.002)
    return dict(ends=[v[0] for v in ends],source=['20','s_3623712','s_3623730','s_3623734'],recess_m=1.37,
        arch_openings=4,retired_end_vertices=len(retire),p06_vertices_retained=len(t.data.vertices))