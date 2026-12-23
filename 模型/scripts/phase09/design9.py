"""Selective infill, walking hierarchy and cross-links on the surveyed road network.
No OSM controls are moved. Dimensioned alignments are proposals, not survey evidence.
"""
from network9 import *
def save_shapes(fn,items):
    save(TEMP9/(fn+'.json'),{k:sh.to_wkb(g,hex=True) for k,g in items.items()})
def read_shapes(fn):
    return {k:sh.from_wkb(v) for k,v in read(TEMP9/(fn+'.json')).items()}
def notable(g,a=.06,r=.025):
    keep=[p for p in parts(g,minarea=a) if not p.buffer(-r).is_empty]
    return merge(keep).buffer(0)
def tidy(g,exclusion,amin=.05,r=.02):
    # Perform differences against true perimeter coordinates last. Never put another
    # slab with the same Z over the source asphalt.
    g=simple(g,.002).difference(exclusion)
    return notable(g,amin,r)
def junctions():
    # Original 47/46 and 50/46 centreline misses are about 2 m. Their asphalt
    # already overlaps. Treat these as T junctions without changing either line.
    xy=[]
    for i,l in lanes.items():
        for j,g in lanes.items():
            if i>=j:continue
            pts=sh.get_coordinates(l.intersection(g)).tolist()
            for t in ([l.coords[0],l.coords[-1]]):
                if 1e-5<g.distance(Point(t))<2.15:pts.append(list(t))
            for t in ([g.coords[0],g.coords[-1]]):
                if 1e-5<l.distance(Point(t))<2.15:pts.append(list(t))
            for p in pts:
                if not any(np.linalg.norm(np.subtract(p,q['xy']))<.12 for q in xy):
                    xy.append(dict(xy=p,roads=sorted(k for k,v in lanes.items() if v.distance(Point(p))<2.16)))
    return xy
def returns():
    junc=junctions()
    base=simple(merge([campus,apron,shapes[deck_names[2]].intersection(campus.buffer(15))]),.012)
    pts=sh.points([row['xy'] for row in junc])
    avoid=merge([paving.buffer(.055),bays.buffer(.16),no_pave.buffer(.09)])
    taken=[];results=[]
    # Multi-scale closing on individual corners only. Wide parallel sections,
    # steep median noses, gardens, stairs and entrances must remain open.
    for r in [4.65,3.5,2.5,2.08,1.94,1.81,1.65,1.05]:
        g=base.buffer(r,quad_segs=13).buffer(-r,quad_segs=13).difference(base)
        for p in parts(g,minarea=.18):
            if p.area>min(14,r*r*1.12) or p.length>min(25,r*6.8) or p.buffer(-.109).is_empty:continue
            dist=sh.distance(pts,p.centroid);row=junc[np.argmin(dist)]
            if dist.min()>9.75 or avoid.intersection(p).area>.018:continue
            if p.distance(campus)>.05 or p.distance(decks.boundary)>.03:continue
            if p.distance(shapes['Env_Road_Tertiary'])<.1:continue
            if any(p.intersection(t).area>.012 for t in taken):continue
            if p.intersection(sidewalk).area>.04 and r>3.55:continue
            if 58 in row['roads'] and 59 in row['roads'] and p.centroid.x<72 and r>2.08:continue
            # Close to steep cuts, control widening by the true distance from the deck.
            depth=max(sh.distance(decks,sh.points(sh.get_coordinates(p))))
            if depth>(1.38 if p.centroid.y>12 or p.centroid.x<-237 else 1.95):continue
            taken.append(p)
            results.append(dict(xy=p.centroid.coords[0],radius=r,area=p.area,depth=depth,roads=row['roads']))
    clipped=tidy(merge(taken),merge([decks,paving,bays,no_pave]),.13,.054)
    # The ascent to the far north court ends against a steep hill. Round the
    # last apron instead of cutting a fictitious road through the ridge or fence.
    k=62;l=lanes[k];pt,u=tf(l,l.length)
    cap=Point(pt).buffer(width[k]/2,quad_segs=12)
    cap=tidy(cap,merge([decks,paving,no_pave.buffer(.24)]),.3,.1)
    return clipped,cap,results,junc
def north_flare(turns):
    # The north return changes tangent again 4.6 m beyond the junction.
    # Keep its centre. Ease only the outer tyre/body edge over a further 12 m.
    a,b,c=np.asarray(lanes[64].coords)[-3:][::-1]
    u=(c-b)/np.linalg.norm(c-b);right=-left(u)
    s=np.linspace(.14,13.78,33)
    ps=b+s[:,None]*u
    low=ps+right*2.42
    high=ps+right*(2.54+.485*np.sin(np.pi*s/13.83)**2)[:,None]
    edge=Polygon(np.vstack([low,high[::-1]]))
    # Ease the radius into this flare. Stop at the original asphalt.
    corner=turns.intersection(box(-274.,146.,-268.,153.5))
    q=merge([edge,corner.buffer(.107,quad_segs=8)])
    q=tidy(q,merge([decks,paving,bays,no_pave,turns]),.01,.009)
    assert q.distance(no_pave)>.75 and q.distance(paving)>2
    return q
def main():
    turns,cap,turnmeta,nodes=returns()
    flare=north_flare(turns)
    extension=merge([turns,cap,flare])
    roadway=merge([decks,extension])
    oldwalk=tidy(sidewalk,extension,.015,.01)
    # Main-axis corners may cut the ends of the existing raised sidewalks. Reflow
    # the 1.56 m strip around those corners and place lowered tails on every opening.
    cliparea=box(200,-217.5,310,43)
    splitwalk=sidewalk.intersection(cliparea)
    rawcorners=turns.intersection(splitwalk.buffer(1))
    # Only replace the width lost at the curved corner, no long blind return stubs.
    wall=merge([roadway,paving,bays,no_pave])
    sidepatch=tidy(rawcorners.buffer(1.47).intersection(splitwalk.buffer(1.35)),wall,.14,.067)
    # Seal the legacy 20-25 mm seam against the boulevard where it is raised.
    seams=splitwalk.buffer(.052,quad_segs=3).intersection(shapes[deck_names[1]].buffer(.046,quad_segs=3)).difference(wall)
    newwalk=merge([oldwalk,sidepatch,seams])
    newwalk=merge([newwalk,newwalk.intersection(cliparea).buffer(.0045,quad_segs=2).intersection(roadway.buffer(.003))])
    paths={};notes={};series={};walklines={};edges=defaultdict(list)
    def link(name,w,*points,rounded=True,area='connector'):
        g=Line(points);s=g.buffer(w/2,cap_style=('round' if rounded else 'flat'),quad_segs=7)
        assert name not in paths,name
        paths[name]=s;notes[name]=dict(width=w,kind=area,points=list(g.coords))
        walklines[name]=g
    def side(name,k,p,q,sign,w=2.18,block=0.):
        l=lanes[k]
        d,e=l.project(Point(p)),l.project(Point(q))
        a=substring(l,min(d,e),max(d,e))
        g=a.offset_curve(sign*(width[k]/2+w/2+block-.105),quad_segs=9)
        if e<d:g=sh.reverse(g)
        pts=list(g.coords)
        link(name,w+.19,*pts,area='sidewalk')
        # Fill the concave side at kinks to meet the true carriageway.
        if block==0:paths[name]=merge([paths[name],a.buffer(width[k]/2+.50,cap_style='flat').intersection(paths[name].buffer(.28))])
        notes[name].update(road=k,side=sign)
    # South gate pair and the teaching precinct. Align the lake link to the
    # pavement that comes in from the east at -128, not the old paint at -143.
    link('GateMedian',3.68,(242.2,-206.4),(245.68,-206.45),(259.50,-206.45),(263.1,-206.45))
    link('LakeMedian',3.52,(241.50,-129.50),(244.57,-129.52),(249.20,-129.58),(255.2,-129.58),(259.98,-129.38),(264.5,-129.12),(267.,-127.10))
    paths['LakeEastFlare']=Polygon([(262.6,-128.),(264.,-130.5),(269.,-127.77),(270.,-125.44),(265.4,-126.05),(262.9,-126.89)])
    link('LakeLandingWest',2.44,(249.72,-129.9),(249.72,-129.10))
    link('LakeLandingEast',2.44,(254.95,-129.87),(254.95,-129.16))
    link('LakeBypass',3.22,(239.,-169.33),(245.28,-168.6),(259.6,-168.65),(264.50,-168.72))
    link('SquareIslet',3.95,(250.5,-93.4),(250.55,-103.9))
    link('SquareSouth',2.6,(250.55,-103.9),(250.50,-110.7),(247.0,-113.2))
    link('SquareSouthEast',2.18,(250.55,-110.6),(257.45,-113.2))
    link('LibraryWalk',3.,(196.,-23.),(219.,-23.),(224.2,-23.4),(229.0,-21.2),(240.,-18.1))
    link('GardenWest',3.0,(193.,-64.9),(207.,-65.),(213.6,-64.4),(220.9,-60.8),(226.,-55.7),(226.,-49.))
    # Parallel paths beside the teaching doors. They terminate at existing
    # aprons or another path, never at the centre of a segmented parking bay.
    side('LearningEastWest',56,(-37,-147),(245,-157),-1,2.33)
    side('LearningNorthSouth',54,(73,-203),(84,-51),1,2.25)
    side('LearningToSquare',55,(24,-102),(244,-105),-1,2.28)
    side('LearningWest',55,(-32,-101),(37,-102),1,2.04)
    side('TrackPromenade',51,(-30,-192),(-34,-27),-1,2.12)
    side('TrackNorth',51,(-34,-27),(-28,10),-1,2.12)
    side('TeachingSouthA',50,(-30,-192),(83,-204),1,2.18)
    side('TeachingSouthB',50,(139,-210),(245,-217),1,2.12)
    # Bypass the seven parked cars on the building side. The arch of the A05
    # porch and existing entrance landings stay in the earlier phase.
    link('ParkingBypass',2.28,(79.8,-200.25),(83.7,-197.7),(88.9,-197.0),(132.1,-201.0),(136.9,-202.7),(140.6,-206.0),area='sidewalk')
    link('A07corner',2.2,(201.,-157.6),(204.7,-156.9),(205.,-151.3))
    link('A05corner',2.2,(118.5,-155.6),(119.7,-151.6),(120.4,-146.8))
    link('A02cross',2.9,(26,-106.9),(27.8,-102.5),(31,-99.0),(36.5,-98.2))
    link('A06end',2.7,(80,-119),(73.5,-118.4),(69.85,-118.4))
    link('A05end',2.7,(80.,-169.4),(73,-169.),(69.0,-169.2))
    link('AdminSouth',3.24,(150,-97),(150,-103.0),(149.6,-107.3))
    # Green courts to dining and dormitories. Keep all access to roadside bays.
    side('WestResidence',49,(-270,-149.4),(-275,88.7),1,2.14)
    side('CanteenNorth',53,(-281,-9),(-186.,6),-1,2.0)
    side('CourtWest',45,(-281,4),(-185,21),-1,1.96)
    side('CourtEast',48,(-184,21),(-182,96),-1,2.0)
    side('GymNorth',47,(-187.85,99),(-79.2,90),-1,2.10)
    side('GymWest',47,(-188,99),(-192.4,150.0),1,1.97)
    side('DormCrest',46,(-254,152),(-92,154),1,2.1)
    link('C13turn',2.57,(-198.,163.55),(-198.,159.7),(-198.,155.8),(-196.07,152.1),(-196.,146.7))
    link('GymWestTie',2.42,(-195.91,109.),(-192.55,109.),(-189.26,109.),(-188.92,104.),(-185.87,99.96),(-181.,98.47))
    link('C12turn',2.35,(-254,155.5),(-254,154.3),(-252.,155.3))
    link('C04turn',3.3,(-281.5,-151.1),(-274.6,-150.2),(-269,-149.2),(-262.8,-148.3))
    link('C04bturn',3.3,(-282,-106),(-277.4,-107.2),(-271.1,-108.35),(-266.8,-109.5))
    link('C05turn',2.84,(-289.,-25.),(-277.1,-25.1))
    link('C07turn',2.95,(-282.,89.0),(-272.,88.1))
    link('CourtsJoint',2.36,(-193.,89.2),(-190.,94.),(-185,96.),(-181.,98.45))
    link('CourtGates',2.75,(-194.,54.),(-181.8,53.9))
    link('WestCourtN',2.26,(-277.,81.2),(-274.,85.),(-272.,88.))
    # Gym and dining street crossing. Adjacent stands have a steep back wall.
    # Keep the public walking path to the west opening, clear of the seats.
    side('GymApproach',53,(-185,6),(-129,21),1,2.02)
    link('ArenaPair',3.3,(-185.,1.8),(-185.,6.96),(-186.0,10.8),(-189.,16.5),(-190.6,21.),(-192.4,25.))
    link('GymAccess',3.28,(-135.,23.9),(-130.,24.0),(-130.,29.))
    # Northern courts and training wings.
    side('TrainingApproach',44,(442,-196),(536,-162),1,2.13)
    side('TrainingReturn',57,(533,-71),(485,-71),1,2.05)
    link('EastBridgeTie',2.46,(484.,-79.),(484.9,-75.1),(492.,-75.1))
    side('UpperCourt',62,(-18,215),(31.9,251.8),-1,1.83)
    link('UpperJoin',2.34,(32.7,247.5),(36.5,248.),(39.,250.66),(41.5,252.9),(44.,253.5))
    link('TrackLink',2.15,(-39.,-23.45),(-33.,-24.1),(-30.9,-24.4))
    side('StadiumSouth',50,(-86.,-188.),(-30.,-192.),1,1.97)
    link('StadiumCorner',2.3,(-37.5,-185.8),(-35.7,-182.3),(-31.6,-181.66),(-27.45,-181.25))
    link('HillsideTurn',2.26,(-84.,94.7),(-76.9,92.4),(-72.5,92.4))
    link('AxisCorner',2.83,(69.5,-154.5),(70.1,-159.1),(73.,-159.3),(77.2,-158.9),(80.5,-154.8))
    link('SouthCorner',2.56,(69.,-198.),(70.,-194.45),(73.1,-194.5),(78.2,-195.1),(82.2,-198.5))
    link('GateSide',2.45,(222.,-207.1),(234.,-207.85),(241.,-206.25),rounded=False)
    link('EastTurn',2.42,(482.,-178.),(487.,-174.),(491.9,-170.),(495.,-170.),(501.,-171.9))
    # Short stairs specified separately. The landing surfaces in these strips
    # are solved as part of the same local grading pass.
    link('HighSpine',3.80,(67.0,-0.15),(67.,30.05))
    side('CollegeNorth',52,(-28.,10.9),(28,2),-1,2.07)
    side('StairAccess',52,(28,2),(84,-1),1,2.06)
    side('NorthPond',45,(147.,17.),(180.,26.),-1,2.06)
    link('PondExit',2.4,(179.75,29.3),(180.0,30.5))
    # A level waiting area at each end of a longitudinal flight inside the bank.
    # Along-bank layout permits both landings without narrowing either carriageway.
    link('LibraryBank',2.45,(148.58,14.16),(154.55,15.012))
    link('LibraryToe',2.39,(154.72,11.21),(154.34,14.99))
    link('LibraryHead',2.39,(148.81,14.22),(148.4,18.38),(148.5,20.95))
    # Upper level U path along the rear of the C09 hall. The existing
    # forecourt and the measured approach are left fully walkable.
    side('XiuyaWest',59,(-2.,66.),(-2.,141.),-1,1.94)
    side('XiuyaEast',59,(99.,127.),(100.,101.),-1,1.61)
    link('C11Approach',2.31,(94.39,143.0),(97.,143.0))
    link('C11Corner',2.23,(92.92,143.),(92.92,136.22),(91.48,134.67),(84.48,134.67),(81.25,131.67),(61.8,131.67),area='frontage')
    # Actual column faces and stair cheeks project beyond the coarse OSM outline.
    # Bend each walking line within the original proposed 2 m apron.
    notes['CanteenNorth']['points']=notes['CanteenNorth']['points'][:-1]+[(-196.1,1.10),(-191.6,2.62),(-188.7,3.35),(-185.27,3.89)]
    notes['DormCrest']['points']=[(-254.3,154.4),(-249.8,155.38),(-243.2,157.3)]+notes['DormCrest']['points'][1:-1]+[(-99.0,156.45),(-94.3,155.69),(-91.78,155.36)]
    notes['XiuyaEast']['points']=[(96.36,126.85),(96.31,126.6),(96.42,116.3),(96.69,101.15)]
    for k in ['CanteenNorth','DormCrest','XiuyaEast']:
        walklines[k]=Line(notes[k]['points'])
        paths[k]=merge([paths[k],walklines[k].buffer(.83,quad_segs=6)])
    return locals()

# Label, road, desired centre, crossing treatment.
# A crossing at the foot of a plaza or at an intersection of shared concrete
# streets may be a level contrasting inlay instead of full zebra paint.
specs=[
 ('SouthWest',41,245.65,-206.42,'zebra'),('SouthEast',40,259.5,-206.42,'zebra'),
 ('LakeWest',41,245.,-129.54,'zebra'),('LakeEast',40,260.,-129.37,'zebra'),
 ('LakeBypassWest',41,245.,-168.42,'inlay'),('LakeBypassEast',40,260.,-168.54,'inlay'),
 ('Fan',42,250.5,-96.,'zebra'),('Median',55,250.55,-104.3,'inlay'),
 ('LibraryEast',41,217.,-23.0,'zebra'),('GardenWest',41,213.8,-64.7,'inlay'),
 ('A03_A04',56,26.,-148.,'zebra'),('A05_A06',56,119.9,-151.9,'zebra'),('A07_A08',56,203.,-154.,'zebra'),
 ('BetweenWings',56,160.,-153.,'inlay'),('GymAxis',54,73.5,-159.05,'inlay'),
 ('A06',54,73.85,-118.9,'zebra'),('A05',54,73.,-169.2,'inlay'),
 ('A02',55,27.6,-102.5,'zebra'),('Admin',55,150.,-102.,'zebra'),
 ('AvenueEast',54,73.,-194.5,'inlay'),('CafeSouth',49,-270.,-149.5,'zebra'),
 ('CafeMain',49,-274.,-108.,'zebra'),('Residence',49,-281.,-25.,'inlay'),
 ('CourtWest',49,-276.,88.5,'zebra'),('CourtEast',48,-186.,54.,'inlay'),
 ('Gym',45,-130.,31.,'zebra'),('Kitchen',53,-185.,7.,'zebra'),
 ('CanteenToCourt',45,-190.,19.5,'inlay'),
 ('Ridge',46,-198.,159.,'zebra'),('CourtNorth',47,-192.6,109.,'inlay'),
 ('HillPath',45,67.,13.,'zebra'),('A01',52,28.,2.,'zebra'),('Qizhi',52,84.,-1.,'inlay'),
 ('Library',52,154.83,10.4,'zebra'),('Pond',45,148.4,18.9,'zebra'),
 ('Track',51,-35.,-24.,'inlay'),('D04link',51,-31.,-181.65,'inlay'),
 ('Upper',63,39.3,250.,'inlay'),('Training',45,493.,-169.7,'inlay')]
def complete():
    d=main()
    roadway,newwalk,extension=[d[k] for k in ['roadway','newwalk','extension']]
    paths,notes=d['paths'],d['notes']
    marks={}
    for name,k,x,y,skin in specs:
        x,y,t,w=at(k,x,y)
        marks[name]=dict(road=k,xy=[x,y],angle=t,width=w,style=skin)
        # Provide a flared pad where two existing landings are offset, without
        # widening the road or adding an orphan pad on the opposite bank.
        if name not in ['Gym','Ridge','Pond','Xiuya','Boya','CanteenToCourt','SouthEast','SouthWest','LakeWest','LakeEast','LakeBypassWest','LakeBypassEast','Library','HillPath']:
            if name in ('Training','Upper'):
                # A rounded waiting pad where the street starts to curve into the court.
                paths['ramp_'+name]=crossline(x,y,t,w,2.42).buffer(1.59,cap_style='flat',quad_segs=5).buffer(-.72).buffer(.72,quad_segs=9)
            else:
                paths['ramp_'+name]=crossline(x,y,t,w,1.90).buffer(1.54 if skin=='zebra' else 1.30,cap_style='flat',quad_segs=5).buffer(-.23).buffer(.23,quad_segs=6)
    safe=merge([facade.buffer(.13),stairs.buffer(.026),bays.buffer(.035),apron.buffer(.001),
                merge([stadium,*[h[0]for h in panels.values()],*lakes]).buffer(.14),
                shapes['P07_Retaining_Stone'].buffer(.075),shapes['Env_Huizhi_Garden'].buffer(.04)])
    stone=merge([safe,paving,newwalk,roadway])
    design=uniongs(list(paths.values()),.009)
    # Small transitions at jogs in the walking network.
    together=uniongs([design,hard,extension,newwalk],.022)
    soften=design.buffer(.65,quad_segs=5).buffer(-.65,quad_segs=5)
    design=merge([design,soften]).buffer(-.024).buffer(.024,quad_segs=4)
    add=tidy(design,stone,.155,.064)
    add=merge([g for g in parts(add) if g.distance(hard)<.36 and g.area>.235])
    stats={}
    for k in notes:
        s=paths[k]
        stats[k]=dict(length=d['walklines'][k].length,new=add.intersection(s).area,
            encroaches=s.intersection(safe).area,over_old=s.intersection(hard).area)
    # Heal surveyed small residual lawns between arcs and crossings. Exclude
    # planted islands, old slabs, buildings, steps and original kerb lines.
    envelope=merge([paving,decks,apron,newwalk,extension,add,stairs,bays]).buffer(.045,quad_segs=3)
    holes=[Polygon(a) for p in parts(envelope)for a in p.interiors if .05<Polygon(a).area<5 and Polygon(a).distance(add)<.12]
    safe_centers=[(490.4,-173.5),(147.8,-99.1),(84.8,-200.1),(76.6,-156.5),(-34.8,-184.8),(-189.6,96.1)]
    healed=[]
    for g in holes:
        if min(Point(p).distance(g)for p in safe_centers)>.52:continue
        healed.append(g.buffer(.168,quad_segs=5))
    add=notable(merge([add,merge(healed).difference(stone)]),.18,.043)
    save_shapes('design',dict(returns=d['turns'],cap=d['cap'],flare=d['flare'],roadway=roadway,walk=newwalk,ext=extension,add=add,walkpatch=d['sidepatch']))
    save_shapes('tracks',paths)
    log('junctions, returns, area, ends, curb reflow',len(d['nodes']),len(d['turnmeta']),round(d['turns'].area,1),round(d['cap'].area,1),round(d['sidepatch'].area,1))
    log('walk additions',round(add.area,1),len(parts(add)),len(notes))
    log('adjust for',[(k,round(v['encroaches'],1))for k,v in stats.items()if v['encroaches']>.8])
    save(OUT/'alignment.json',dict(junctions=d['nodes'],returns=d['turnmeta'],flare_area=d['flare'].area,cap_area=d['cap'].area,walks=notes,cross=marks,stats=stats,healed=[list(g.centroid.coords)[0]for g in healed]))
if __name__=='__main__':complete()
