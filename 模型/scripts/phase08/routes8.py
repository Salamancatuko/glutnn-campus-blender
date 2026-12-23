from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

from traverse8 import tops,floor
from collections import defaultdict
paths={}
def path(k,*pts,width=.86,cap=85.):
    assert k not in paths
    paths[k]=dict(points=pts,width=width,cap=cap)
def layout():
    # Waypoints follow the actual turns around piers, centre rails and the opposite-facing bays.
    for k,x,y,r,z,w,h in read(D/'doors.json')['glazing']:
        if k.startswith('A') and k[1].isdigit() and k!='A01S':
            a=math.radians(r)
            trail={'A01N':6,'A02S':28,'A02N':5,'A03S':22,'A03N':6,'A04S':24,'A04N':8,'A05S':26,'A05N':9,'A06S':22,'A06N':7,'A07S':34,'A07N':9,'A08S':22,'A08N':6}[k]
            path(k,*[(x+q*math.sin(a),y-q*math.cos(a)) for q in [.41,trail]])
    path('A01S',(28,-32.77),(28,-36),(25.5,-37.83),(25.5,-52.25))
    path('Qizhi',(81.27,-40.57),(81.27,-12.55))
    path('GymToCafe',(-183.98,-14.81),(-183.98,5.31))
    path('C01',(-227,-102.94),(-227,-114.2))
    path('C01ramp',(-224,-103.58),(-218.7,-103.58),(-210.19,-103.58),(-210.19,-105.94),(-220.46,-105.94),(-220.46,-109.1))
    path('C01east',(-196.11,-63.92),(-185.43,-63.92))
    path('C02',(-229,-181.1),(-229,-196.45))
    path('C02north',(-229,-117.50),(-229,-111.8))
    path('C03',(-316.,-199.9),(-315.39,-201.94),(-321.48,-204.64),(-324,-204.34),(-324,-220.3))
    path('C04',(-327,-160.41),(-327,-162.52),(-320.,-162.52),(-318,-161.94),(-291.6,-161.94),(-291.6,-151),(-278.02,-151.))
    path('C04b',(-338,-116.96),(-338,-118.55),(-306,-118.55),(-306,-106),(-275.94,-106))
    path('C05',(-298.48,-26.06),(-296.1,-25),(-280.39,-25))
    path('C05N',(-329,18.07),(-329,37.43))
    path('C07',(-315,47.99),(-315,37.08))
    path('C07E',(-305.39,89),(-275.6,89))
    path('C09',(67,52.34),(67,26.1))
    path('C09east',(71.2,37.85),(89.,38.52),(95.,40.9))
    path('C10',(44,73.76),(44,97.65),(44.52,99.17))
    path('C10main',(44,96.65),(60.,96.65),(60.,99.13))
    path('C11',(61,114.68),(61,133.61),(56.,134.1),(56.,136.13))
    path('C12',(-265.91,172.49),(-265.53,170.64),(-257.01,172.32),(-254,171.59),(-254,155.5))
    path('C13',(-189,176.01),(-189,174.12),(-178.39,174.12),(-178.39,175.83),(-176.02,175.83),(-176.02,157.28))
    path('C14',(-91.67,163.36),(-91.0,162.8),(-91,154.96))
    path('C15',(-131.,107.35),(-131.,97.))
    path('B01',(231.,-221.86),(231,-212.71),(227.37,-211.48),(227.37,-206.1),(200.52,-206.1),(200.52,-197.3))
    path('GateLink',(227.37,-206.1),(230.7,-206.1),(235.59,-208.9),(241.98,-208.9),(241.97,-205.1))
    path('B02a',(154.,-6.09),(154.,10.29))
    path('B02a_E',(189.23,-38.97),(189.7,-44.25),(189.7,-56.87),(197.,-56.89),(197,-24.))
    path('B02a_under',(197.,-46.9),(187.1,-46.9),(175.,-47.1),(147.,-47.1),(125.,-47.1),(115.,-47.),(105.,-45.),(99.,-40.),(84.,-40.),cap=5.8)
    path('B02a_W',(117.,-2.33),(115.36,-2.42),(104.69,-2.42),(104.69,.15))
    path('B02a_W_N',(115.39,-2.4),(115.39,2.45))
    path('B02b',(149.5,-73.34),(149.5,-99.))
    path('B03_S',(441.04,-170.03),(440.,-174.31),(440.,-178.46),(440.86,-183.02))
    path('B03_W',(413.,-86.5),(397.54,-86.5))
    path('B03_through',(390.65,-114.62),(401.,-114.6),(409.69,-114.12),(411.49,-112.66),(416.,-112.54),(436.51,-112.56),(447.,-114.7),(464.,-112.),(477.3,-112.))
    path('B03_lake',(395.,-110.),(385.94,-110.),(378.,-111.),(367.,-116.56))
    path('B04_S1',(534.42,-139.98),(535.88,-141.21),(536.,-143.03),(536.,-159.92))
    path('B04_S2',(538.25,-138.57),(538.52,-140.44),(536.,-142.97),(536.,-145.74))
    path('B04_N',(534.,-92.95),(534.76,-96.35),(535.,-112.),(484.16,-112.))
    path('Bridge',(473.,-112.),(498.71,-112.))
    path('D01',(-130.,51.3),(-130.,31.2))
    path('D02',(-162.92,-85.),(-153.83,-85.))
    path('D02link',(-174.,-5.),(-161.35,-7.05),(-150.2,-15.6))
    path('D04',(-111.,-213.14),(-111.,-186.02))
    for k,x in [('West',-141.5),('East',-85.5)]:
        path('D04_'+k,(x,-205.),(x,-213.82))
        path('D04_'+k+'N',(x,-193.),(x,-190.))
    path('CourtW',(-248.,79.13),(-248.,92.36))
    path('CourtE',(-213.,82.56),(-213.,91.74))
    path('CourtGateE',(-189.,54.81),(-197.67,54.91),width=.64)
    path('CourtGateW',(-279.68,50.09),(-267.51,50.02),width=.64)
    path('PondW',(154.49,58.),(127.8,58.))
    path('PondS',(180.,28.1),(180.,39.31))
    # Extra walks from the second visual pass. The D03 centre handrails split each inner stair.
    def radial(u,r):
        return [-111.10+r*math.cos(math.radians(u)),-135+r*math.sin(math.radians(u))]
    path('NorthTrack',*[radial(u,138.76) for u in np.linspace(72.45,107.55,31)])
    for j,deg in enumerate([72.375,83.807,84.193,95.807,96.193,107.625]):
        path('D03_'+str(j+1),radial(deg,138.53),radial(deg,149.46),width=.64 if 1<=j<=4 else .86)
    path('D03_E',(-75.06,-6.29),(-77.18,-4.64),(-76.85,-3.43),(-74.63,-1.18),radial(74.68,138.76))
    path('D03_W',(-153.2,-13.23),(-153.44,-8.54),(-153.16,-4.24),radial(107.55,138.76))
    path('GateArches',(489.,-156.),(485.03,-141.3),(483.48,-132.03),(483.79,-112.),(484.39,-88.84),(484.89,-70.9))
    for name,x,y in [('ThirdPlaza',118.21,-176.8),('FourthPlaza',120.79,-129.3)]:
        path(name,(x-11.88,y-10.39),(x,y-10.39),(x+11.90,y-10.39))
    for prefix,side in [('SquareWest',-1.),('SquareEast',1.)]:
        path(prefix,(250.5,-88.),*[ (250.5+side*10.03*math.cos(t),-49.+10.03*math.sin(t)) for t in np.linspace(-math.pi*.5,math.pi*.5,21)],(250.5,-27.4))
    path('Plinth',(250.5,-60.1),(250.5,-54.1))
    return paths
def blockers():
    buckets=defaultdict(list)
    for o in B.objects:
        k=o.name
        if o.type!='MESH' or o.hide_render:continue
        if not (isbuild(k) or k.startswith(('P06_Trim','P08_','P07_Retaining','P07_Terrace_Links','P07_D04','Env_Pad','Env_Sports_Courts','Env_Track_And_Pitch','SG_','Lamp_','Bench_','flag_','bins_','shed_','board_'))):continue
        if k.startswith(('P08_Border_','P08_Floor_')) and 'upper' not in k:continue
        v=world(o);t=triangles(o)
        if len(t)==0:continue
        a=v.min(0);b=v.max(0)
        bvh=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
        for x in range(math.floor((a[0]-.5)/15),1+math.floor((b[0]+.5)/15)):
            for y in range(math.floor((a[1]-.5)/15),1+math.floor((b[1]+.5)/15)):
                buckets[x,y].append((k,bvh))
    return buckets
def route(key,s,h,obs):
    gaps=[];jumps=[];low=[];count=0;dist=0.;peaks=[]
    width=s['width'];cap=s['cap'];pts=np.asarray(s['points'])
    for p,q in zip(pts,pts[1:]):
        delta=q-p;L=np.linalg.norm(delta);unit=delta/L
        lateral=np.array([-unit[1],unit[0]])
        basis=np.linspace(p,q,1+int(math.ceil(L/.081)));dist+=L
        for off in [0,width/2,-width/2]:
            prev=None
            for x,y in basis+lateral*off:
                x,y=float(x),float(y)
                z,k=floor(h,x,y,cap,skip=('P08_Stair_B02a_E','P08_Floor_B02a_E_upper') if key=='B02a_under' else ())
                count+=1
                if k==ter:gaps.append([round(x,3),round(y,3),round(z,3),off])
                if prev is not None and abs(z-prev[2])>.193:
                    jumps.append([round(abs(z-prev[2]),3),round(x,3),round(y,3),k,prev[3],off])
                if prev is not None:peaks.append(abs(z-prev[2]))
                for name,bvh in obs[math.floor(x/15),math.floor(y/15)]:
                    a=bvh.ray_cast((x,y,z+.115),(0,0,1),1.865)[0]
                    if a is not None and a.z>z+.18:low.append([name,round(x,3),round(y,3),round(a.z-z,3),off])
                    if prev is not None:
                        # Vertical wall panels and narrow rails between adjacent stations.
                        for hh in (.49,1.04,1.65):
                            u=V((prev[0],prev[1],prev[2]+hh));v=V((x,y,z+hh))-u
                            a=bvh.ray_cast(u,v.normalized(),v.length)[0]
                            if a is not None:
                                low.append([name,round(x,3),round(y,3),round(a.z-z,3),off]);break
                prev=(x,y,z,k)
    return dict(m=dist,samples=count,steps_max=round(float(max(peaks)),4),gaps=gaps,jumps=jumps,low=low)
if __name__=='__main__':
    h=tops();obs=blockers();layout()
    out={}
    for k,r in paths.items():
        d=route(k,r,h,obs);out[k]=d
        if d['low'] or d['jumps'] or d['gaps']:log(k,'soil',len(d['gaps']),d['gaps'][:1],'jump',len(d['jumps']),d['jumps'][:1],'obstacles',len(d['low']),d['low'][:1])
    rec=dict(**logsrc(),paths=paths,reports=out,routes=len(out),samples=sum(d['samples']for d in out.values()),length=sum(d['m'] for d in out.values()))
    log('walk',rec['routes'],rec['samples'],rec['length'])
    save(D/('route_'+args()[0]+'.json'),rec)