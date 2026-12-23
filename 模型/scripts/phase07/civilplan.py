"""Registration of paths, plazas and the principal changes of level in site coordinates."""
from design import *
P=read(D/'profiles.json')
def sample_road(k,x,y):
    l,w,t=streets[k];p=P[str(k)];s=l.project(Point(x,y))
    return float(np.interp(s,p['s'],p['z']))
def flat(*xy,w=3):
    return LineString(xy).buffer(w/2,cap_style='flat',quad_segs=4)
def merged(items):
    return sh.union_all(items,grid_size=.002).buffer(0)
def soften(g,r=.15):
    return g.buffer(-r,quad_segs=3).buffer(r,quad_segs=3)
def tidy(g,r=.004):
    return sh.set_precision(g.simplify(r,preserve_topology=True).buffer(0),.004)
def aprons(q):return merged([flat(*pts,w=w) for w,*pts in q])
def flight(name,x,y0,y1,width,z0,z1,count,n,landing=1.6,plinth=.62,divide=.0,axis='N'):
    assert y1>y0 and z1>z0
    return dict(name=name,axis=axis,x=x,y0=y0,y1=y1,width=width,z0=z0,z1=z1,count=count,n=n,landing=landing,plinth=plinth,divide=divide)
flights=[
 flight('Qizhi_library',84.3,-39.1,-14.65,16.,4.538,10.755,4,10,2.35,.43,1.44),
 flight('Stadium_canteen',-185.,-13.9,1.9,8.3,3.605,7.825,3,9,1.87,.32,.54),
 flight('Qizhi_south',28.,-51.,-38.85,12.2,5.225,9.295,2,12,2.12,.35,.62),
 flight('Gym',-130.,36.8,41.45,13.,9.166,10.075,1,6,1.0,.30,.0),
 flight('Xiuya_mid',44.,76.7,94.9,5.6,18.735,22.155,3,7,2.35,.26,.0),
 flight('Xiuya_north',61.,116.6,130.4,5.6,22.155,25.565,3,7,1.68,.26,.0),
 flight('Boya',-131.,99.2,106.65,7.4,11.395,13.575,2,7,1.55,.26,.0),
 flight('Courts_E',-213.,85.8,89.52,4.2,9.275,11.525,1,13,1.,.22,.0),
 flight('Courts_W',-248.,81.33,88.8,4.2,8.725,11.525,2,9,1.4,.22,.0)]
# Local flight coordinates run toward positive y. Two approaches use a quarter turn.
flights.extend([
 flight('Business',-229.,-195.18,-182.15,4.55,-2.06,2.365,3,9,1.34,.23),
 flight('Qinggong',-324.,-219.48,-205.35,4.45,-5.54,-.315,3,10,1.27,.23),
 flight('Xuanyu',-254.,156.15,169.1,4.35,11.94,16.035,3,8,1.30,.22),
 flight('Dorm9',-91.,156.42,163.20,4.,15.15,18.225,2,9,1.2,.23),
 flight('Training_E',536.,-156.5,-140.85,4.,3.86,8.225,3,9,1.54,.22),
 flight('Command',-111.,-211.25,-205.34,4.2,-3.46,-1.425,1,12,1.,.2),
 flight('Pond_W',58.,-153.7,-130.,2.5,10.96,16.48,4,9,2.10,.18,axis='W'),
 flight('Pond_S',180.,29.96,38.72,2.5,8.87,10.92,2,6,1.52,.18),
 flight('Bridge_W',112.,475.25,480.55,3.3,3.815,6.232,1,14,1.,.2,axis='E'),
 flight('Bridge_E',112.,487.2,497.2,3.3,6.37,8.225,1,11,1.,.2,axis='E')])
# Keep plateaus clear of stair openings.
additional=[
 ('entryGym',box(-137,36.6,-123,36.85),9.091),
 ('entryBoya',box(-135,98.85,-127,99.20),11.32),('BoyaTop',box(-135,106.65,-127,108.25),13.5),
 ('midLow',box(40,72.5,48,76.7),18.66),('midHigh',box(40,94.9,48,98.0),22.08),
 ('northLow',box(57,113,65,116.6),22.08),('northHigh',box(57,130.4,65,134),25.49),
 ('courtWlow',box(-250.6,79.5,-245.4,81.33),8.65),('courtWhigh',box(-250.6,88.8,-245.4,90.7),11.45),
 ('courtElow',box(-215.6,84.3,-210.4,86.05),9.2),
 ('A01north',box(23,-4.1,33,-1.4),9.25)]
def stair_poly(f,m=0.):
    w=f['width']/2+f['plinth']+m
    return af.rotate(box(f['x']-w,f['y0'],f['x']+w,f['y1']),{'N':0,'W':90,'E':-90}[f['axis']],origin=(0.,0.))
stair_mask=merged([stair_poly(f) for f in flights])
# North portal of library has a 3.50 m raised concourse.
portico=box(115.45,-7.4,192.55,-1.14)
# South gate's original pavers run continuously across its doors.
apron=Polygon(orig['SG_Apron_Plaza'][:4,:2]).convex_hull
apron=sh.MultiPoint(orig['SG_Apron_Plaza'][:8,:2]).convex_hull
# Conserve the scene's existing artwork and water footprints.
poolwalk=lakes[0].buffer(4.44).difference(lakes[0].buffer(2.14))
poolpath=merged([poolwalk,flat((307,-132.),(311.9,-139.4),w=2.35),
    flat((300.5,-127.7),(281.5,-123.8),(260.,-127.9),w=2.4),
    flat((307.,-125.7),(319.8,-110.5),(338.,-116.2),(342.,-124.),w=2.35),
    flat((349.,-192.4),(353.6,-209.6),w=2.6)])
# Walks follow the existing fan, sculpture pad and north circle.
hzpath=aprons([
 (3.4,(250.5,-96.),(250.5,-62.1)),(3.25,(250.5,-35.6),(251.,-6.25)),
 (3.05,(237.1,-49.),(211.3,-49.)),(3.05,(263.9,-49.),(292.,-49.)),
 (3.1,(251.,14.2),(250.,28.5)),(2.4,(240.6,4.),(219.,3.6)),(2.4,(261.3,4.),(286.1,1.1)),
 (2.45,(238.,-69.),(229.,-63.),(226.,-49.),(228.,-31.),(241.5,-18.),(251.,-17.)),
 (2.45,(263.,-69.),(273.,-63.),(276.,-49.),(273.,-31.),(262.,-18.),(251.,-17.))])
# Keep the fan outside the north-south corridor, so the old steps no longer rise through grass.
fan=Polygon([(250.5+r*np.cos(t),-83.+r*np.sin(t)) for r,tlist in ((22.,np.linspace(52,128,17)),(10.,np.linspace(128,52,17))) for t in np.radians(tlist)])
# The old fan was cast on a much lower datum than its top edge. Give it a level base and stairs.
# Local plazas are draped on the same triangles as the terrain.
entry_paths=[
 (10.8,(28,-32.),(28,-55.7)),(7.5,(28,-3.8),(28,3.)),
 (5.1,(37.,-74.6),(37.,-100.8)),(2.85,(28.,-52.5),(64.,-52.5),(83.8,-52.5)),
 (2.85,(-29.,-52.5),(16.,-52.5),(28.,-52.5)),
 (4.6,(37.,-55.65),(37.,-51.8),(28.,-51.8)),
 (10.5,(-130,46.9),(-130.,30.5)),(7.,(-130,30.6),(-130.,21.)),(5.4,(-131.,96.),(-131.,108.)),
 (3.1,(-185.,-15.5),(-185.,8.)),(4.0,(-201.,-18.),(-169.,-18.),(-164.,-27.)),
 (3.6,(-168.7,-42.),(-172.,-18.),(-174.,-4.),(-166.,9.),(-148.,15.2)),
 (4.1,(-36.,-24.),(-59.,-22.),(-70.,-10.),(-77.,-5.)),
 (2.5,(-248.,80.35),(-234.,80.35),(-232.9,58.),(-233.,14.)),
 (2.6,(-278.,81.2),(-254.,80.55),(-248.,80.55)),(2.35,(-196.3,73.55),(-186.1,73.5)),
 (3.4,(-280.,14.),(-268.,14.5),(-251.,16.5),(-221.,19.6),(-185.,22.)),
 (3.2,(-195.,21.),(-192.6,82.),(-192.,91.)),
 (7.4,(-227.,-104.4),(-227.,-115.9)),(3.1,(-279.,-110.),(-183.,-110.),(-168.,-115.)),
 (3.,(-279.,-14.),(-252.,-14.),(-197.,-14.),(-185.,-17.4)),
 (4.,(-197.,-61.),(-182.,-61.),(-182.,-109.)),(3.6,(-182.,-61.),(-183.,-17.)),
 (3.,(-282.,-59.),(-256.,-59.)),(3.,(-279.,-148.),(-259.,-148.)),
 (4.,(-229.,-179.),(-229.,-200.)),(3.3,(-286.,-151.),(-296.,-151.)),
 (3.1,(-280.,-106.),(-311.,-106.)),(3.6,(-281.,-25.),(-301.,-25.)),
 (3.4,(-277.,89.),(-308.,89.)),(3.1,(-324.,-201.),(-324.,-225.)),
 (3.8,(-254.,151.),(-254.,174.)),(3.4,(-176.,156.),(-176.,173.)),(3.6,(-91.,152.),(-91.,164.)),
 (6.,(67.,38.),(67.,41.7)),(4.,(44.,72.5),(44.,98.1)),(4.,(61.,113.2),(61.,134.)),
 (2.8,(18.,76.),(42.,75.5),(68.,75.5)),(2.8,(18.,95.85),(62.,95.85),(77.,96.1)),
 (2.35,(17.,131.6),(82.,131.6)),(3.2,(-1.,105.),(6.,105.)),(2.9,(93.,114.),(100.,114.)),
 (2.4,(6.,140.),(-2.,140.)),(2.4,(95.,143.),(88.,143.)),
 (2.9,(34.,251.5),(47.,254.),(51.,259.5)),(2.6,(-18.,220.),(-11.,210.)),
 (3.,(235.,-170.),(246.,-170.)),(3.,(238.,-123.),(245.,-123.)),
 (2.75,(164.,-168.),(160.,-168.),(160.,-123.),(156.,-123.)),
 (3.6,(82.,-169.),(73.,-169.)),(3.05,(85.,-119.),(74.,-119.)),
 (3.1,(-16.,-119.),(-31.,-119.)),(3.1,(-16.,-165.),(-37.,-165.)),
 (3.1,(96.,-76.),(81.,-76.)),(3.1,(106.,-67.),(96.,-67.),(96.,-76.)),
 (4.7,(154.,-74.6),(154.,-97.3)),(3.4,(182.,-65.),(210.,-65.)),
 (3.,(193.,-23.),(217.,-23.)),(2.95,(279.,-55.),(288.,-58.)),
 (3.4,(431.,-49.),(430.,-17.)),(3.4,(472.,-112.),(502.,-112.)),
 (3.6,(440.,-170.),(442.,-201.)),(3.4,(533.,-79.),(533.,-73.)),
 (3.4,(536.,-136.),(536.,-163.)),(3.8,(-111.,-203.),(-111.,-216.))]
for k in ['A03','A04','A05','A06','A07','A08']:
    x1,y1,x2,y2=sites[k].bounds; x=(x1+x2)*.5
    for y,sg,r in [(y1,-1,50 if y1<-150 else 56),(y2,1,56 if y2<-150 else 55)]:
        line=streets[r][0];p=line.interpolate(line.project(Point(x,y)))
        entry_paths.append((4.6,(x,y-sg*1.2),(x,y+sg*3.7),(x*.6+p.x*.4,p.y)))
# Northeast lake has its own narrow loop and a link to the dormitory road and central avenue.
pondwalk=merged([lakes[1].buffer(4.52).difference(lakes[1].buffer(2.40)),aprons([
 (2.1,(180.,41.),(180.4,26.)),(2.1,(156.,58.),(142.,58.),(126.,58.))])])

# Replace oversized unconnected hardstanding with entrance spurs and a few low plazas.
paved=[box(116,-1.16,192.,1.99),box(140.,1.8,168.,8.85),box(77.,-10.85,91.8,-1.),
       box(76.18,-14.65,92.42,-7.62),box(76.18,-44.,92.42,-39.1),
       box(-142.,42.4,-118.,46.91),box(-138.,41.45,-122.,42.6),box(18.8,-38.86,37.2,-31.52),
       box(-189.5,-19.8,-180.5,-13.9),box(-189.5,1.9,-180.5,3.75),box(61.,40.55,73.,41.55),
       box(-233.2,-108.8,-220.8,-104.3),box(21.,-53.3,42.,-51.),box(-138.,36.35,-122.,36.82)]
for k in ['A03','A04','A05','A06','A07','A08','A02']:
    x1,y1,x2,y2=sites[k].bounds; x=(x1+x2)*.5
    paved.extend([box(x-6.2,y1-3.65,x+6.2,y1+.19),box(x-5.8,y2-.25,x+5.8,y2+2.88)])
    additional.append((k+'_step',paved[-2],heights[k]))
    additional.append((k+'_back',paved[-1].difference(asphalt.buffer(1.17)),heights[k]))
reserved=merged([apron,stair_mask,stadium,*[p for p,z in panels.values()],*lakes,Point(304,-129).buffer(4.04),Point(250.5,-49.).buffer(13.52),Point(251.,4.).buffer(10.3)])
structures=merged([g for k,g in outline.items() if k!='B01'])
excl=merged([reserved,structures])
curves=[]
for k,(l,w,typ) in streets.items():
    if typ=='Primary':
        curves.append(l.offset_curve(-w*.5-.814,quad_segs=4).buffer(.756,cap_style='flat',quad_segs=4))
    if typ=='MainAxis':
        curves.extend([l.offset_curve(side*(w*.5+.804),quad_segs=4).buffer(.78,cap_style='flat',quad_segs=4) for side in (-1,1)])
curb=merged(curves).difference(apron.buffer(.04)).difference(asphalt.buffer(.02))
# Partition pavement layers once. Their surfaces will use the exact same triangles as the TIN.
surfaces={}
def set_surface(name,raw,up):
    g=tidy(raw)
    surfaces[name]=(g,up)
    return g
filled=tidy(apron)
for typ in ('Primary','Secondary','Tertiary','MainAxis','Campus'):
    poly=merged([p for k,p in polyroad.items() if streets[k][2]==typ])
    g=set_surface('Env_Road_'+typ,poly.difference(filled),.055)
    filled=merged([filled,g])
roadways=merged([g for g,z in surfaces.values()])
blocked=merged([filled,excl])
for name,p,up in [('P07_Entry_Terraces',merged(paved),.075),('Env_Feimeng_Walkway',poolpath.difference(lakes[0].buffer(2.13)),.075),
    ('Env_Huizhi_Paths',hzpath,.075),('P07_Xiuya_Walk',pondwalk,.069),
    ('P07_Footways',aprons(entry_paths),.074),('Env_Road_SidewalkCurbs',curb,.152)]:
    g=set_surface(name,soften(p.difference(blocked),.075) if name!='P07_Entry_Terraces' else p.difference(blocked),up)
    blocked=merged([blocked,g])
paths=merged([p for k,(p,z) in surfaces.items() if not k.startswith('Env_Road_')])
if __name__=='__main__':
    for k,(g,z) in surfaces.items():print(k,round(g.area),len(sh.get_parts(g)))
    print('gate',apron.bounds,apron.area,'road area',asphalt.area,roadways.area)
    print('overlap',[(k,round(roadways.intersection(g).area,2)) for k,g,z in platforms+additional if g.intersects(roadways)])
    print('stairs',[(f['name'],round(stair_poly(f).intersection(roadways).area,2),round(stair_poly(f).intersection(structures).area,2)) for f in flights])
