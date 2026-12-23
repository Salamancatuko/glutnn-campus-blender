"""Xiuya south (#01, c06, s_3623715/b,r). Four end sections are one storey lower.
Only the two photographed blocks have their roofline changed. The foyer, entries, bridge, stairs,
ground and back wing retain their previous meshes. Coordinates below are in the campus datum.
"""
from plant10 import *
from library10 import ac
G='Xiuya residences';E='Residence details'
YEL='MAT_Wall_DormYellow';R='MAT_Roof_RedTile';MC='MAT_Mullion_Charcoal';WW='MAT_Wall_WhiteGray'
def gable(b,detail,ln,x1,x2,y,z,d,r,s1=.492,s2=.492):
    # Flat ridge and both staggered gable returns run parallel to the original ridge.
    cx=(x1+x2)/2.;w=x2-x1
    b.box((cx,y,z+.064),(w+.022,d+.033,.141),WW)
    tri=[(y-d*.5,z+.119),(y+d*.5,z+.119),(y,z+r+.125)]
    b.loft([[(x,m,n)for m,n in tri]for x in [x1,x2]],YEL)
    a=atan2(r,d/2);run=d/2+.561
    for s in [-1,1]:
        angle=-s*a;rot=Rx(angle);l=run/cos(a)
        c=V(((x1-s1+x2+s2)/2,y+s*run/2,z+.178+r-run*r/d))
        b.box(c,(w+s1+s2,l,.154),R,rot)
        for x,e in [(x1-s1*.486,s1),(x2+s2*.486,s2)]:
            if e>.2:
                b.box((x,c.y,c.z-.145),(e+.074,l,.145),WW,rot)
                b.box((x,c.y,c.z-.235),(e*.777,l-.164,.085),sand,rot)
        b.box((c.x,y+s*(run-.059),z+.037-.562*2*r/d),(w+s1+s2,.123,.217),white)
        detail.tube((x1,y+s*(run+.086),z-.154),(x2,y+s*(run+.086),z-.154),.075,cream,9)
        for j in range(1,1+int(w/3.5)):
            x=x1+j*w/(int(w/3.5)+1);dy=run-.768
            if ln==0:continue
            zz=z+.21+r-dy*2*r/d
            detail.tube((x,y+s*dy,zz-.16),(x,y+s*dy,zz+.439),.055,white,9)
            detail.tube((x,y+s*dy,zz+.382),(x,y+s*dy,zz+.448),.069,metal,9)
    b.tube((x1-s1-.03,y,z+r+.19),(x2+s2+.03,y,z+r+.19),.124,R,12)
    for x,u in [(x1,-1),(x2,1)]:
        if (s1 if u<0 else s2)<.25:continue
        detail.box((x+.026*u,y,z+r*.46),(.076,.663,.627),MC)
        for j in range(6):detail.box((x+.068*u,y,z+r*.46-.239+j*.094),(.062,.663,.026),dark,Ry(.25*u))
def frame(b,p,m,w,h,n=2,glass=False):
    # A dark reveal, the same two glazing slots as the existing faculty wings and clear transom.
    def part(x,y,z,dx,dy,dz,k):b.box(p+m@V((x,y,z)),(dx,dy,dz),k,m)
    if glass:
        part(0,-.008,0,w+.046,.06,h+.054,'MAT_Window_DarkRecess')
        part(0,-.052,0,w,.024,h,'MAT_Glass_ArchDark')
        part(0,-.086,0,w,.011,h,'MAT_Glass_SemiRefl')
    front=-.122 if glass else -.025
    for i in range(n+1):
        part(w*(i/n-.5),front,0,.049,.062,h+.059,white)
    for u in [-1,1]:part(0,front,u*h/2,w+.096,.094,.058,white)
    if h>1.1:part(0,front,.248*h,w,.064,.054,white)
def xiuya():
    key='C09_Xiuya_South';prefix='P065_'+key
    assert len(B.objects[key].data.vertices)==33584 and len(B.objects[prefix].data.vertices)==698
    # Move the intact roof service house, solar array and tank together onto the raised western section.
    def lift(bm,o):
        for j in range(14288,14928):
            p=bm.verts[j]
            assert p.co.z>15.45 and 24.3<p.co.x+62<52.31
            p.co.x-=5.25;p.co.z+=3.10
    replace_part(key,[],lift);replace_part(prefix,list(range(204)))
    shell=Batch('Xiuya_Upper',G);join=Batch('Xiuya_Fenestration',G);bands=Batch('Xiuya_Roof_Details',G)
    trim=Batch('Xiuya_Bays',G);pipes=Batch('Xiuya_Risers',G)
    details=[]
    for x0,x1,y,depth,z,n in [(5,57,64.2,18.,34.16,13),(76.06,113.94,65.2,19.94,34.12,9)]:
        pitch=(x1-x0-2.4)/n;a=x0+1.2+pitch*2;b=x1-1.2-pitch*2
        front=y-depth*.5;back=y+depth*.5
        shell.box(((a+b)/2,y,z+1.516),(b-a,depth,3.169),YEL)
        for j,(u,v,zz,left,right)in enumerate([(x0,a,z,.514,.026),(a,b,z+3.1,.561,.561),(b,x1,z,.026,.514)]):
            gable(shell,bands,j==1,u,v,y,zz,depth,min(depth*.155,3.06),left,right)
        details.append(dict(x=[x0,a,b,x1],y=y,eaves=[z,z+3.1,z],levels=[5,6,5]))
        # The taller block also has a sheltered upper rear gallery.
        for s in [-1,1]:
            shell.box(((a+b)*.5,y+s*(depth/2+.047),z+3.034),(b-a+.34,.258,.178),white)
        shell.box(((a+b)*.5,back+.608,z+.053),(b-a+.041,1.372,.175),WW)
        shell.box(((a+b)*.5,back+1.215,z+1.157),(b-a+.03,.074,.078),dark)
        iz=ceil((b-a)/.179)
        for t in range(iz+1):join.box((a+(b-a)*t/iz,back+1.215,z+.638),(.032,.044,1.072),dark)
        for i in range(n):
            x=x0+1.2+pitch*(i+.5)
            if a<x<b:
                frame(join,V((x,front,z+1.661)),I,2.068,1.551,2,True)
                frame(join,V((x,back,z+1.618)),Rz(pi),1.84,1.617,2,True)
                shell.box((x-pitch*.5,back+.618,z+1.609),(.16,1.348,3.049),cream)
            for j in range(5):
                zh=18.66+.14+(.54+j)*(z-18.8)/5
                if j==0 and abs(x-31)<3.5:continue
                bay=i%2==0
                py=front-(.343 if bay else .098)
                width=2.34 if bay else 1.906
                frame(trim,V((x,py,zh)),I,width,1.742 if bay else 1.502,2)
                if bay:
                    for side in [-1,1]:
                        pos=V((x+side*1.139,front-.21,zh))
                        trim.box(pos,(.039,.276,1.755),'MAT_Glass_SemiRefl')
                        trim.box(pos+Z*.412,(.076,.282,.054),white)
                # The tiny high windows and exhaust gaps alternate with paired projecting bays.
                if i<n-1:
                    frame(trim,V((x+pitch/2,front-.006,zh+.352)),I,.918,.529,2,True)
        shell.box((b,back+.61,z+1.614),(.148,1.368,3.066),cream)
        for i in range(n+1):
            x=x0+1.2+pitch*i
            if 28.<x<34.:continue
            top=z+(3.062 if a+.001<x<b-.001 else -.04)
            if i%2==0:
                pipes.tube((x-.445,front-.183,18.815),(x-.445,front-.183,top),.055,cream,9)
                pipes.beam((x-.445,front-.174,top-.186),(x-.445,front-.612,top-.141),.109,.111,white)
                for j in range(5):
                    pipes.box((x-.445,front-.106,19.859+j*3.05),(.142,.235,.061),sand)
    shell.finish(.005);join.finish(.002);trim.finish(.003);pipes.finish()
    return details
def otherbays():
    # Actual outside bay centres and spacing (no changes to the inward looking galleries).
    # Column start XYZ; module pitch; number of columns/floors; floor pitch; normal.
    runs=[('C05',(-380.44,-53.87,7.39),3.733,15,6,3.055,-1.),
          ('C07',(-399.94,61.23,12.69),3.935,8,6,3.062,-1.),
          ('C10',(4.56,90.23,23.86),3.942,9,5,3.046,-1.),
          ('C11',(8.56,131.21,27.27),3.895,5,5,3.046,-1.),
          ('C15',(-187.94,113.73,15.28),3.943,9,5,3.041,-1.)]
    amounts={}
    for k,p,dx,columns,levels,fh,sgn in runs:
        mat=Rz(sgn*pi/2);point=V(p);b=Batch(k+'_Casements',E,p,mat);f=Batch(k+'_Grilles',E,p,mat)
        count=0
        for j in range(columns):
            x=-dx*j;bay=j%2==0
            for l in range(levels):
                z=l*fh
                frame(b,V((x,-.341 if bay else -.102,z)),I,dx*.613 if bay else dx*.504,1.749 if bay else 1.502,2)
                if bay:
                    for h in [-1,1]:
                        b.box((x+h*dx*.296,-.222,z),(.053,.267,1.732),'MAT_Glass_SemiRefl')
                        b.box((x+h*dx*.296,-.224,z+.423),(.067,.273,.05),white)
                    if l<levels-1:
                        b.box((x,-.271,z+1.008),(dx*.709,.512,.135),WW)
                        b.box((x,-.456,z+1.537),(dx*.693,.037,.037),MC)
                        for n in range(18):
                            b.box((x+dx*.342*(n/8.5-1),-.456,z+1.302),(.017,.019,.469),MC)
                if j>=columns-1:continue
                if j%2==1 and l>=1:
                    ac(f,(x-dx*.5,-.007,z+.343),I,.803);count+=1
                else:frame(b,V((x-dx*.5,-.003,z+.33)),I,.777,.503,2,True)
            if j%2==0 and j<columns-1:
                u=x-dx*.625
                b.tube((u,-.087,-1.566),(u,-.087,fh*levels-1.735),.052,cream,8)
                for l in range(levels):b.box((u,-.064,l*fh-.472),(.133,.142,.048),sand)
        b.finish(.002);f.finish()
        amounts[k]=dict(upper_outdoor_units=count,modules=columns*levels)
    return amounts
def accents():
    b=Batch('Xiuya_Azaleas',G,(67,42,0))
    rng=random.Random(171)
    for side in [-1,1]:
        for i in range(15):
            y=41.883+i*.363;x=67+side*6.599
            s=height(x,y,'P08_Beds_C09')
            if s<10:continue
            shrub(b,(x-67,y-42,s+.314),(.446,.449,.396),tint(olive,rng.uniform(.755,1.167)),rng,58,[pink,petal(.691,.022,.031)],.132)
    if b.v:b.finish()
def make():
    stepped=xiuya();amount=otherbays();accents()
    return dict(source=['01','08','17','18','19','27','c06','s_3623715'],xiuya=stepped,reused_equipment_offset=[-5.25,0,3.1],exterior_details=amount)
