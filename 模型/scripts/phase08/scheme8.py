"""Pedestrian alignment. All coordinates are local metres, +Y north.
Reference measurements inform surface type and orientation. Unphotographed access points are inferred.
"""
from geo8 import *
from inspect8 import basis,ports
from shapely import affinity as af
def strip(pts,w,cap='flat'):return LineString(pts).buffer(w*.5,cap_style=cap,join_style='mitre')
def square(x,y,w,h,ang=0):return af.rotate(box(x-w/2,y-h/2,x+w/2,y+h/2),ang,origin=(x,y))
def plate(k,poly,z,mat='concrete_plaza',how='pad'):
    pads.append((k,poly,z,mat,how))
def path(k,w,*p,mat='concrete_plaza'):
    walks.append((k,strip(p,w),mat))
def land(k,x,y,w,h,z,ang=0,mat='concrete_plaza',how='pad'):plate(k,square(x,y,w,h,ang),z,mat,how)
def stairs(k,x,y,end,w,z0,z1,counts,landing=1.35,rails=True,openbase=False):
    # All flights climb north in the local campus grid.
    run=(end-y-landing*(len(counts)-1))/sum(counts);rise=(z1-z0)/sum(counts)
    assert .24<=run<=.65 and .085<rise<=.182,(k,run,rise)
    d=dict(x=x,y0=y,y1=end,width=w,z0=z0,z1=z1,counts=counts,rest=landing,rise=rise,run=run,rails=rails,openbase=openbase)
    flights[k]=d
    return d
def placed(k,p):
    return af.rotate(p,90,origin=(0.,0.)) if k=='B02a_W' else p
def stairbox(k,f,extra=0.):
    return placed(k,box(f['x']-f['width']/2-extra,f['y0'],f['x']+f['width']/2+extra,f['y1']))
def treads(key):
    d=flights[key];z=d['z0'];y=d['y0']
    for j,n in enumerate(d['counts']):
        for i in range(n):
            v=y+d['run'];z+=d['rise'];yield y,v,z,i==0,False;y=v
        if j+1<len(d['counts']):
            v=y+d['rest'];yield y,v,z,False,True;y=v
def plan():
    # Western academic / residential district. Keep the existing clinic entrance facing south.
    path('C04_corner',2.72,(-278,-151),(-291.6,-151),(-291.6,-161.94),(-327,-161.94),(-327,-159.4))
    path('C04b_corner',2.96,(-279,-106),(-306,-106),(-306,-118.55),(-338,-118.55),(-338,-116.1))
    land('C04',-327,-161.36,8.5,3.94,2.036)
    land('C04b',-338,-118.06,10.3,4.36,3.935)
    land('C04_turn',-292.9,-150.45,4.38,4.48,2.02)
    land('C04b_turn',-307.48,-106.02,5.28,4.34,3.914)
    # South steps to C03 are skew to its facade. Join the base of the original porch and landing.
    plate('C03',Polygon([(-326.50,-205.38),(-321.46,-205.38),(-311.84,-201.2),(-313.56,-198.0),(-326.5,-202.92)]),-.312)
    land('C02',-229.9,-181.32,6.6,1.74,2.369)
    land('C02_N',-228.5,-116.93,6.0,2.42,3.075)
    path('C01_E',3.3,(-199,-63.86),(-185.4,-63.86),(-182.,-61.))
    land('C01_E',-195.72,-63.92,6.9,3.0,3.699,90)
    # Dormitory doors and forecourts
    land('C05_E',-297.25,-25.65,5.82,3.87,5.686,90)
    path('C05_E',3.5,(-300.,-25.),(-278.,-25.))
    land('C07_E',-304.27,89.,6.,3.8,10.994,90)
    path('C07_E',3.12,(-307.,89.),(-275.,89.))
    land('C05_N',-329,18.6,5.76,2.46,5.692)
    stairs('C05_N',-329,19.82,35.91,3.45,5.692,8.938,[5,5,5,5],2.21)
    land('C05_top',-329,36.77,3.9,1.74,8.938)
    land('C07_low',-315,37.75,3.64,1.76,9.094)
    stairs('C07_S',-315,38.62,46.31,3.22,9.094,10.981,[6,6],1.40)
    land('C07_S',-315,47.5,7.45,2.40,10.981)
    # From the north court road to the four upper residence entrances
    plate('C12',Polygon([(-270,168.8),(-258,171.14),(-256.3,169.08),(-251.52,169.08),(-251.52,175.44),(-258.4,175.44),(-270.,172.66)]),16.047)
    land('C13_bot',-176,171.69,4.6,1.31,16.135)
    stairs('C13',-176,172.34,175.01,3.56,16.135,17.205,[7])
    land('C13',-183.9,176.06,18.75,2.12,17.205)
    land('C13_entry',-189.,175.55,7.4,3.12,17.205)
    stairs('C14',-91,156.42,162.31,4.,15.15,18.232,[9,9],1.19)
    land('C14',-91.27,163.19,5.13,1.78,18.232)
    stairs('C15',-131,99.2,106.05,7.4,11.395,13.58,[7,7],1.46)
    land('C15',-131,107.12,8.2,2.16,13.58)
    # Xiuya, including the elevated cross-walks; do not cross the retaining-wall rails.
    land('C10',51.83,98.76,23.74,2.72,22.157)
    land('C11',58.55,134.59,13.4,5.02,25.568)
    land('C10_rear',61,115.24,6.0,2.74,22.155)
    land('C09_rear',44,74.88,6.1,3.67,18.734)
    # Keep the 16 existing steps and turn the immediate carriageway into the light paved forecourt.
    aprons.append(('C09',Polygon([(56.5,36.7),(58.4,36.11),(75.8,36.03),(77.55,36.5),(77.55,40.6),(73.05,41.39),(60.99,41.39),(56.5,40.39)])))
    path('C09_cross',3.6,(67,26.1),(67,36.7))
    path('C09_east',2.74,(74.,37.9),(89.,38.5),(96.,41.2))
    # Two levels of the east library link. The upper runs bridge over the underpass.
    stairs('B02a_E',189.7,-55.63,-45.2,4.52,2.775,6.35,[10,10],1.55,True,True)
    land('B02a_E_base',190.82,-56.95,6.76,2.68,2.775)
    land('B02a_E_upper',189.72,-41.66,4.65,7.10,6.35,how='deck')
    path('B02a_E',3.25,(193.,-56.95),(197.,-56.95),(197.,-22.8))
    path('B02a_E_foot',3.25,(197.,-56.95),(197,-65.))
    path('B02a_through',2.95,(197.,-46.9),(187.1,-46.9),(175.,-47.1),(147.,-47.1))
    path('B02b_west',3.26,(84.,-40.),(99.,-40.),(105.,-45.),(115.,-47.0),(126.,-47.1),(149.,-47.1))
    path('B02b_court',4.55,(149.5,-39.),(149.5,-56.1))
    path('B02b_front',7.38,(149.5,-99.),(149.5,-89.5))
    path('B02b_axis',4.6,(145.,-89.4),(154.4,-89.4))
    land('B02b',149.5,-91.77,8.25,2.52,2.952)
    # B03: broad, light concrete under the projecting stairs per 3623736. Cover both routes to campus.
    walks.append(('B03_front',Polygon([(389.,-122.),(386.,-105.),(386.,-89.),(392.,-80.),(392.,-74.),(404.95,-73.),(405.,-80.),(404.98,-122.)]),'concrete_plaza'))
    path('B03_edge',4.35,(396.,-113.),(396.,-143.),(397.6,-143.))
    path('B03_lake',3.2,(386.,-110.),(378.,-111.),(367.,-116.62))
    path('B03_north',3.18,(393.,-82.),(392.,-59.),(390.,-43.),(431.,-42.))
    path('B03_pass',4.26,(391.,-114.7),(426.2,-114.7),(447.,-114.7),(464.,-112.),(476.,-112.))
    path('B04_upper',4.2,(496.,-112.),(510.,-112.),(535.,-112.),(535.,-91.6))
    land('B03_stair',395.18,-77.78,3.16,4.75,3.884)
    land('B03_hall',401.84,-93.48,6.52,11.33,3.881)
    stairs('B03_S',440.,-177.92,-175.18,5.5,3.207,4.08,[5])
    plate('B03_S',Polygon([(436.52,-175.19),(443.51,-175.19),(443.51,-171.67),(436.52,-173.47)]),4.08)
    stairs('B04_S',536.,-156.5,-144.46,4.,3.86,8.49,[9,9,9],1.39)
    plate('B04_S',Polygon([(533.4,-144.475),(538.61,-144.475),(538.61,-140.12),(533.4,-141.98)]),8.49)
    # Foot of the external stair flights on three teaching blocks.
    for k in ('A04','A05','A06'):
        q=build[k];sg=1 if k=='A04' else -1
        x,y=q['x'],q['y']
        path(k+'_side',2.36,(x,y-12.02),(x+sg*12.92,y-12.02),(x+sg*12.92,y-7.9))
    # Disconnected footway ends at road shoulders and the loop in front of the west stand
    path('D02_link',2.85,(-174.,-5.),(-161.35,-7.05),(-150.2,-15.6))
    path('D02_end',2.6,(-166.,-30.),(-153.,-30.))
    land('B02a_W_base',115.18,-2.21,2.38,2.99,6.154)
    stairs('B02a_W',-2.42,-114.,-105.65,2.52,6.154,8.125,[6,6],1.36)
    land('B02a_W_top',104.69,-2.4,1.94,2.65,8.125)
    path('B02a_W_turn',1.94,(104.69,-2.36),(104.69,.25))
    path('B02a_W_base',2.36,(115.28,-2.42),(115.28,-.72),(117.32,-.72))
    path('B02b_W',3.0,(108.,-67.),(97.,-67.),(96.,-76.),(82.,-76.))
    path('Gate_lane',3.2,(231.,-224.),(231.,-213.))
    # Complete the short path on both sides of the B04 arch road.
    path('Arch_N',3.64,(483.,-112.),(487.62,-112.))
pads=[];walks=[];flights={};aprons=[]
plan()
