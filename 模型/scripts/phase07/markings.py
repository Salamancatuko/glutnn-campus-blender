"""Lay out traffic paint on the new wearing course. Cut paint exactly along the TIN
so the decals never intersect the road, even at changes of slope."""
from measure import *
from collections import defaultdict
m=np.load(D/'terrain.npz')
def at(id,x,y):
    l,w,typ=streets[id]
    s=l.project(Point(x,y))
    p=l.interpolate(s);a=l.interpolate(max(0,s-.28));b=l.interpolate(min(l.length,s+.28))
    return p.x,p.y,np.degrees(np.arctan2(b.y-a.y,b.x-a.x)),w
def trans(x,y,ang,u,v):
    c,s=np.cos(np.radians(ang)),np.sin(np.radians(ang))
    return (x+u*c-v*s,y+u*s+v*c)
# Barriers/paint are placed on straight stretches clear of the junction quadrants.
zebra=[(40,259,-205),(41,246,-205),(40,260,-143),(41,245,-143),
       (42,251,-96),(56,-47,-148),(53,-113,22),(45,-130,31),
       (49,-277,7),(52,153,10),(51,-31,-115),(47,-131.,95.),(54,75,-118),
       (50,30,-199),(58,67,29),(45,484,-112)]
humps=[(40,260,-188),(41,246,-188),(40,260,-118),(41,244,-118),
 (45,-157,29),(45,449,-29),(46,-391,-58),(46,-333,137),(47,-65,46),
 (48,-185,46),(49,-278,-77),(50,-130,-188),(51,-36,-170),
 (52,12,5),(53,-214,0),(54,73,-185),(55,-9,-102),(56,14,-149),
 (57,573,-123),(59,100,119),(62,-49,127),(64,-121,174)]
# Remove any crossing that was originally offset onto a verge.
def valid_list(points,d):
    result=[]
    for k,x,y in points:
        a,b,t,w=at(k,x,y)
        if not roadways.buffer(.055).covers(rect(a,b,d,w-.28,t)):continue
        result.append([a,b,t,w])
    return result
zcenters=valid_list(zebra,3.32)
hcenters=valid_list(humps,.78)
dump(D/'traffic.json',dict(zebra=zcenters,humps=hcenters))
cross=[]
for x,y,t,w in zcenters:
    cnt=int((w-.46)/.80)
    for i in range(cnt):
        cy=(i-(cnt-1)*.5)*.80
        cross.append(rect(*trans(x,y,t,0.,cy),3.25,.405,t))
paint={'Env_Road_Crosswalks':cross,'Env_Road_LaneMarkings':[]}
def strip(g,w):
    return g.buffer(w*.5,cap_style='flat',quad_segs=3)
for i,k in enumerate(['1460082667','1460082668']):
    l,w,t=streets[k]
    # Traffic keeps to the right of the median. One solid yellow inner line per carriageway.
    paint['Env_DoubleYellow_'+str(i)]=[strip(l.offset_curve(w*.5-.19),.15)]
    paint['Env_Road_LaneMarkings'].append(strip(l.offset_curve(-w*.5+.19),.122))
    for j in (-1,1):
        ll=l.offset_curve(j*w/6.)
        paint['Env_Road_LaneMarkings'].extend([strip(substring(ll,s,s+3.7),.136) for s in np.arange(.75,ll.length-2.3,9.77)])
# Clip onto triangles with a vectorised planar intersection, reconstruct height barycentrically.
tridata=[]
for k in surfaces:
    if k.startswith('Env_Road_') and 'Curbs' not in k:
        tridata.append(m[k][m[k+'__tri']].astype(float))
T=np.concatenate(tridata)
G=sh.polygons(T[:,:,:2]);tree=sh.STRtree(G)
result={}
for key,parts in paint.items():
    kinds=np.array(parts)
    a,b=tree.query(kinds,predicate='intersects')
    cuts=sh.intersection(G[b],kinds[a])
    # A clipped triangle can have more than three vertices. Use a triangulation only for
    # non-convex corners, and keep a consistently upward winding for all other cuts.
    nonzero=sh.area(cuts)>1.e-6
    pieces,ii=sh.get_parts(cuts[nonzero],return_index=True)
    pieces=sh.orient_polygons(pieces,exterior_cw=False)
    idx=b[nonzero][ii]
    verts=[];face=[]
    for poly,t in zip(pieces,idx):
        if poly.geom_type!='Polygon' or poly.area<1.e-6:continue
        tri=np.array(poly.exterior.coords)[:-1]
        i=len(verts);verts.extend(tri)
        if len(tri)>3 and poly.convex_hull.area-poly.area>1.e-6:
            for h in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
                ids=np.argmin(((np.array(sh.orient_polygons(h).exterior.coords)[:3,None,:]-tri[None,:,:])**2).sum(2),axis=1)
                face.append(tuple(i+ids))
        else:
            face.extend((i,i+j-1,i+j) for j in range(2,len(tri)))
    xy,ix=np.unique(np.round(np.asarray(verts),5),axis=0,return_inverse=True)
    face=ix.ravel()[np.array(face)]
    a,b,c=xy[face].transpose(1,0,2)
    good=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1])>2.e-6
    result[key+'__tri']=face[good].astype('i')
    result[key]=xy
# Use a single interpolator for all the road marks, curb pavers and transverse joints.
sample=sampler(m[ter],m[ter+'__tri'])
for key in paint:
    xy=result[key]
    result[key]=np.column_stack([xy,sample(*xy.T)+.063]).astype('f')
    print(key,len(xy),len(result[key+'__tri']))
np.savez_compressed(D/'markings.npz',**result)
pavers=[]
for k in ['1460082667','1460082668']:
    l,w,kind=streets[k]
    line=l.offset_curve(-w/2.-.82)
    j0,j1=sorted(line.project(Point(x,-259)) for x in (188.,318.))
    region=surfaces['Env_Road_SidewalkCurbs'][0].buffer(.02)
    sh.prepare(region)
    for i,s in enumerate(np.arange(j0,j1,.82)):
        p=line.interpolate(s);q=line.interpolate(s+.82)
        if not sh.contains(region,LineString([p,q]).buffer(.614,cap_style='flat')):continue
        ang=np.degrees(np.arctan2(q.y-p.y,q.x-p.x))
        pavers.append([(p.x+q.x)*.5,(p.y+q.y)*.5,ang,i%18==7])
dump(D/'pavers.json',pavers)
print('crosswalks',len(zcenters),'speed humps',len(hcenters),'pavers',len(pavers))
