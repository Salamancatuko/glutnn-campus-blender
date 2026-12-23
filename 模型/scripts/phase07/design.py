"""P07 site controls. Preserve P06.6.1 coordinates and assets except specified civil corrections.
Blender is used to sample the source and to author the result; the fit runs in a separate
scientific Python environment. All offsets are local metres relative to the south gate.
"""
from site_data import *
import shapely.affinity as af
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from shapely.ops import substring
from collections import defaultdict
def rect(x,y,w,h,ang=0):
    p=box(x-w/2,y-h/2,x+w/2,y+h/2)
    return af.rotate(p,ang,origin=(x,y)) if ang else p
def xyzpol(k):return np.array(buildings[k]['base_z'])
def subline(l,a,b):
    return substring(l,l.project(Point(a)),l.project(Point(b)))
def path(*xy):return LineString(xy)
def smoothstep(t):
    q=np.clip(t,0,1)
    return q*q*(3.-2.*q)
def tag(k):return int(k[:-2])%100 if k.startswith('15343475') else k.split('-')[0]
def altroad(key,l):
    xy=np.array(l.coords)
    x,y=xy.T
    # Protect the east courtyard of the training wings and the centreline under both portals.
    if key==45:
        xy[4]=[473.0,-41.0]
        xy[1]=[483.3,-134.1]
        xy=np.insert(xy,2,[484.35,-89.32],axis=0)
        xy=np.insert(xy,1,[484.91,-141.58],axis=0)
    if key==46:
        xy[6,1]+=2.1
        # Swing the perimeter road out around Junyi and reconnect on both ends.
        xy=np.insert(xy,2,[[-384.3,-86.8],[-388.8,-70],[-395.0,-34]],axis=0)
        xy[(xy[:,0]>-168)&(xy[:,0]<-58)&(xy[:,1]>=150),1]+=np.array([max(0,154.-v) for v in xy[(xy[:,0]>-168)&(xy[:,0]<-58)&(xy[:,1]>=150),1]])
    if key==47:
        xy[9:11,0]=[-192.55,-192.90]
        xy=np.insert(xy,11,[-191.8,152.],axis=0)
    if key==50:
        # Leave ground for the track-side retaining bank and D04's north walk.
        xy[3:5,1]+=[1.45,1.25]
    if key==52:
        xy[3]=[111.5,3.5]
        xy=np.insert(xy,4,[130.5,7.1],axis=0)
    if key==54:
        # The last approach links two levels by the four stair flights in s_4052727/r.
        xy[-1]=[84.,-39.12]
        xy=np.vstack([xy[:-1],[83.7,-59.4],[84.,-46.4],xy[-1]])
    if key==59:
        xy[1]=[67.2,37.8];xy[2]=[12.7,41.2];xy[3]=[12.4,41.2]
        xy[4,0]=1.81;xy[5,0]=-2.10;xy[6,0]=-1.95
    if key==60:xy=np.array([[67.2,37.8],[92.3,40.3],[114.6,44.7],[120.8,45.]])
    if key==61:xy[0]=[12.7,41.2]
    if key==62:
        xy[-2:]=[[26.0,266.8],[33.2,315.]]
        xy=np.insert(xy,len(xy)-2,[25.1,258.],axis=0)
    if key==64:xy[0]=[-126.,154.]
    # Add points only at long kinks, keeping actual branch endpoints pinned.
    return LineString(xy)
streets={tag(k):(altroad(tag(k),l),9.45 if t=='Primary' else w,t) for k,(l,w,t) in roads.items()}
polyroad={k:l.buffer(w/2,cap_style='flat',join_style='round',quad_segs=4) for k,(l,w,t) in streets.items()}
asphalt=sh.union_all(list(polyroad.values()))
# Corrections where a 30 m sample crossed roofs and where adjacent parts meet at one platform.
heights={k:float(b['base_z']) for k,b in buildings.items()}
heights.update(C01=3.55,C05=5.60,C07=10.90,C15=13.50,D01=10.95,D02=3.15,D03=3.16)
changes={k:round(v-buildings[k]['base_z'],3) for k,v in heights.items() if v!=buildings[k]['base_z']}
# A shared slab for each pair of courts replaces intersecting rectangular DEM pads.
courts={'L01':25.79,'L02':22.27,'L04':11.45,'L07':11.45,'L08':8.65,'L09':8.65,'L14':8.65,'L15':8.65,
        'L10':9.20,'L11':9.20,'L12':9.20,'L13':9.20}
panels={
 'upper':(rect(-232.30,117.95,60.0,57.4,.9),11.45),
 'west':(rect(-252.13,49.83,32.10,60.0,-.62),8.65),
 'east':(rect(-213.4,55.3,32.7,60.0,-1.30),9.20),
 'tennis':(fieldpoly['L02'].buffer(.22,join_style='mitre'),22.27),
 'north':(fieldpoly['L01'].buffer(.22,join_style='mitre'),25.79)}
garden=Point(250.5,-49).buffer(13.89,quad_segs=32)
gate=rect(264.8,-230,88.,30.,-1.9)
# Fill U-shaped dorm and laboratory courtyards, using their own elevations.
sites={k:g for k,g in outline.items()}
for k in ('C01','C02','C05','C07','C15','B02b','B03','B04','A01','A02','A03','A04','A05','A06','A07','A08'):
    sites[k]=sites[k].convex_hull
sites['C09']=sh.union_all([sites['C09'],box(60,48,74,57)])
sites['C10']=sh.union_all([sites['C10'],box(17,97.5,80,114)])
sites['C11']=sh.union_all([sites['C11'],box(17,133,80,145)])
sites['B01']=gate
sites['B02a']=sh.union_all([sites['B02a'].convex_hull,box(119,-53.96,127,-39),box(179,-53.96,188,-39)])
sites['D04']=rect(-111,-199,96.,10.5)
# A flat running track is enforced over the entire oval, including both bends.
stadium=oval.buffer(.55)
platforms=[(k,sh.make_valid(g).buffer(.42 if k not in ('D03','C09','C11','C10','B02a') else .14,join_style='mitre'),heights[k]) for k,g in sites.items()]
platforms.extend([(k,p.buffer(.28,join_style='mitre'),z) for k,(p,z) in panels.items()])
platforms.extend([('track',stadium,3.10),('huizhi',garden,4.79),
    ('terraceN',Point(251.,4.).buffer(10.8),7.565),('library',Polygon([(116,-3.65),(192.8,-3.65),(192.8,3.8),(138,3.8),(116,.15)]),6.025),
    ('gymLanding',box(-142.,42.4,-118.,47.48),10.0),
    ('south_entry',box(224,-246,285,-240.5),0.),
    ('dormEntry',box(60.9,40.9,73.,41.72),15.57),
    ('east_approach',box(76.15,-44.0,92.45,-39.1),4.46),
    ('east_terrace',box(76.15,-14.65,92.45,-7.55),10.68),
    ('A01entry',box(23,-6.8,33,-3.59),9.22),('A01south',box(18.8,-38.85,37.2,-30.8),9.22),
    ('A02back',box(21.,-54,42.,-51.),5.15),('C01entry',box(-233.,-109.,-221.,-104.),3.29),
    ('C01stair',box(-189.55,-19.8,-180.45,-13.9),3.53),('C01high',box(-189.55,1.9,-180.45,3.8),7.75),
    ('pavilion',Point(304,-129).buffer(5.45),-.56)])
# Additional elevation anchors measured at named landings, abutments and common aprons.
# The road wearing course is added above the design levels.
guides=[
 (246,-233,0,4),(262,-233,0,4),(253,-218,0,6),(254,-246,0,8),(224,-243,0,5),(280,-243,0,6),
 (242,-206,.53,6),(262,-206,.52,6),(252,-176,1.15,6),(242,-150,1.93,5),(260,-146,1.97,6),
 (252,-103,2.61,6),(239,-96,2.84,4),(291,-51,4.28,8),(212,-60,3.36,5),
 (290,24,7.08,6),(256,28,7.48,7),(292,36,7.88,5),(207,34,9.21,5),
 (-271,-104,3.45,4),(-278,-46,4.43,5),(-281,-8,5.49,8),(-281,4,5.94,8),
 (-277,72,9.2,7),(-277,137,12.64,5),(-404,19,6.1,5),(-392,137,13.3,4),
 (-382,-89,2.86,5),(-390,-61,4.84,4),(-350,-230,-6.49,6),(-315,-209,-2.78,4),
 (-202,160,15.42,6),(-185,157.7,15.2,6),(-126,154,15.49,6),(-50,151,16.08,5),(-98,154,16.3,6),
 (-235,14,7.77,5),(-185,21,8.28,6),(-186,68,9.7,5),(-184,96,11.58,5),
 (-161,95,11.62,6),(-91,94.6,12.16,6),(-71,82,11.92,5),(-65,35,9.82,7),
 (-107,33,9.2,7),(-130,31,9.01,8),(-164,26,8.42,5),(-219,12,8.12,5),
 (-207,1,7.82,5),(-162,13,7.74,7),(-124,22,7.96,6),(-76,23,8.53,6),(-28,11,9.67,6),
 (-215,-188,.21,4),(-110,-188.6,.16,6),(-45,-192,.25,5),(-35,-147,2.92,6),
 (-31,-101,4.21,6),(-34,-30,7.76,5),(29,-148,3.32,4),(121,-152,2.60,4),(149,-104,3.51,6),
 (77,-98,4.,5),(83,-74,4.74,6),(84,-42,4.46,10),(80,-2,10.87,12),(28,2,9.23,8),(55,-2,10.39,5),
 (110,3,7.37,8),(153,9.5,6.05,11),(174,14,6.43,9),(129,3,6.66,8),
 (112,14,10.31,7),(159,20,8.41,5),(68,13,12.42,8),(65,29,14.45,9),(83,29,14.18,7),
 (67,38,15.52,16),(12,42,15.89,5),(-2,70,18.19,5),(-2,125,22.41,7),
 (64,192,25.04,7),(98,147,24.90,5),(101,100,21.72,6),(119,45,15.85,6),
 (-39,192,19.7,4),(-27,208,21.67,6),(26,252,24.26,5),(32,311,25.65,5),
 (406,-205,2.10,6),(495,-178,3.45,9),(573,-148,4.25,6),(573,-80,7.64,6),
 (484.35,-89.32,6.61,17),(484.91,-141.58,5.93,16),(483,-120,6.04,8),
 (474,-52,5.14,7),(431,-12,5.06,4),(425,0,5.53,6),(348,21,7.22,4)]
