"""Detail plan. Paths and parking cut from the signed, control-aligned TIN."""
from measure import *
from shapely.ops import nearest_points
from scipy.spatial.transform import Rotation
import itertools
def turn(xy,ang):
    a=np.radians(ang);c,s=np.cos(a),np.sin(a)
    return np.asarray(xy)@np.array([[c,s],[-s,c]])
def localbox(x,y,w,h,a):
    return Polygon(turn([[-w/2,-h/2],[w/2,-h/2],[w/2,h/2],[-w/2,h/2]],a)+[x,y])
def foot(*arr,w=2.2):return flat(*arr,w=w)
m=np.load(D/'terrain.npz')
assets=np.load(D/'site_assets.npz')
tpl=read(D/'template_data.json')
mask=read(D/'mask.json')
hat=assets['SG_Center_Planter__M']
def planter(pts):
    p=(pts-hat[:3,3])@hat[:3,:3]
    x,y=p[:,0],p[:,1]
    return ((np.abs(x)<4.76)&(.8<=np.abs(y))&(np.abs(y)<=1.06))|(((x+17.5)/1.9)**2+((y+3.7)/.81)**2<1)|(((x-19.8)/2.27)**2+((y+3.65)/.81)**2<1)
def mask_build():
    rects=[]
    for x,y,w,d,c,s,r in mask['rect']:
        rects.append(localbox(x,y,w*2,d*2,np.degrees(np.arctan2(-s,c))))
    return merged([*rects,structures,apron,portico,Point(304.,-129.).buffer(5.54),box(60.85,41.3,73.1,48.75)])
buildmask=mask_build()
sportmask=merged([stadium,box(-113.2,-185.48,-108.8,-179.4),*[p for p,z in panels.values()],rect(-269.82,49.83,3.6,60.4,-.62),rect(-195.47,55.3,3.7,60.,-1.3)])
walls=[
 [(-159.,-192.46),(-63.,-192.46)],[(79.48,97.95),(94.43,97.95)],
 [(17.6,96.65),(40.9,96.65)],[(47.2,96.65),(79.6,96.65)],
 [(23.,130.5),(57.7,130.5)],[(64.2,130.5),(79.3,130.5)],
 [(-262.2,88.77),(-250.45,88.96)],[(-245.56,89.),(-215.55,89.49)],[(-210.46,89.52),(-201.95,89.71)],
 [(-235.54,20.26),(-234.95,79.45)],[(-230.72,25.84),(-229.36,85.0)],
 [(-263.45,146.13),(-202.5,147.12)],[(30.04,260.1),(40.3,326.5),(97.,317.64),(86.42,250.77)],
 [(75.63,-14.55),(75.63,-7.65)],[(92.97,-14.55),(92.97,-7.65)],
 [(-165.,107.18),(-135.3,107.18)],[(-126.7,107.18),(-93.,107.18)]]
wallmask=merged([LineString(x).buffer(.36,cap_style='square') for x in walls])
extra_steps=[(-111.,-185.46,-179.57,3.15,16),(-329.0,17.99,36.07,3.45,21),(-315.,38.5,48.14,3.22,11)]
extra_stairmask=merged([box(x-w/2-.23,y,x+w/2+.23,yy) for x,y,yy,w,n in extra_steps])
# Repair short discontinuities between the stand, track, paved quadrangles and pedestrian junctions.
westcurve=[(-111.1+45.1*np.cos(a),-36.2+45.1*np.sin(a)) for a in np.radians(np.arange(149.,182.,3))]
eastcurve=[(-111.1+44.5*np.cos(a),-36.2+44.5*np.sin(a)) for a in np.radians(np.arange(1.,46.,3))]
apertures=aprons([
 (2.75,(-165.,-112.),(-166.,-120.),(-155.,-120.)),
 (2.65,(-165.,-57.),(-165.,-48.),(-165.,-40.),(-165.,-29.)),
 (2.65,(-166.,-43.),(-157.,-43.),(-156.2,-36.2)),
 (2.6,(-166.,-30.),(-155.,-30.)),(2.8,(-174.,-5.),(-161.4,-7.),(-151.,-15.)),
 (2.5,(-69.,-10.),(-77.,-4.8),(-79.,-5.6)),
 (2.3,*westcurve),
 (3.1,(-111.,-185.38),(-111.,-188.4)),(3.1,(-111.,-205.4),(-111.,-215.)),
 (2.25,(273.,-55.),(280.,-55.15)),(3.05,(286.,-49.),(292.,-49.)),
 (2.8,(-248.,80.3),(-248.,82.7)),(2.6,(-212.9,85.),(-212.9,86.)),
 (2.4,(-236.,80.97),(-233.,78.85)),
 (2.6,(-198.2,73.55),(-195.,73.55)),

 (3.,(-254.,166.),(-254.,173.)),(3.2,(-176.,167.),(-176.,173.)),(3.,(-91.,161.),(-91.,165.)),
 (2.5,(-323.,-205.6),(-324.,-201.1)),(3.4,(-297.,-150.),(-281.,-150.)),
 (2.65,(-192.,-53.),(-181.,-53.)),(3.45,(-329.,37.),(-329.,16.)),
 (3.,(-332.,37.),(-307.,37.),(-281.,37.)),(3.3,(-315.,37.),(-315.,51.)),
 (3.4,(-227.,-115.),(-227.,-124.)),(3.1,(-178.,-121.),(-160.,-121.)),
 (3.15,(154.,-98.),(154.,-89.)),(3.2,(112.,-89.),(145.,-89.),(154.,-89.),(185.,-89.),(211.,-86.)),
 (3.25,(183.,-88.5),(183.,-76.)),(3.25,(115.5,-89.),(115.5,-76.)),
 (3.05,(93.,-40.),(108.,-40.),(116.,-39.)),(3.05,(84.,-41.),(93.,-40.)),
 (3.,(-183.,-149.),(-183.,-110.)),(2.8,(-183.,-149.),(-197.8,-149.)),
 (2.,(44.,-143.),(44.,-149.8)),(2.,(110.,-190.),(110.,-195.)),
 (2.65,(215.,-169.),(242.,-169.)),(3.,(224.,-124.),(244.,-123.)),
 (2.5,(446.,-190.),(442.,-202.)),(2.7,(473.,-111.),(469.,-111.)),
 (2.4,(375.,-130.),(391.,-143.),(399.,-143.)),

 (2.35,(129.,-25.),(135.,-12.))])
patch=tidy(soften(apertures.difference(merged([blocked,*lakes,structures,wallmask,portico,sportmask,asphalt,extra_stairmask])),.075))
def close_footways():
    # Avoid skinny remnants from overlay rounding.
    return merged([q for q in sh.get_parts(patch) if q.area>.18])
patch=close_footways()
def get_h():
    return sampler(m[ter],m[ter+'__tri'])
def station(name,x,y):
    l,w,t=streets[name];q=l.project(Point(x,y));p=l.interpolate(q)
    a=l.interpolate(max(0.,q-1));b=l.interpolate(min(l.length,q+1))
    ang=np.degrees(np.arctan2(b.y-a.y,b.x-a.x))
    return np.array([p.x,p.y]),ang,w
def lots(h):
    banned=merged([buildmask,asphalt,paths,patch,sportmask,wallmask,stair_mask,curb,*[p.buffer(4.5) for p in lakes]])
    sh.prepare(banned)
    # Each bay follows the local road tangent and sits immediately outside the shoulder.
    # Select the shallowest spaces near the existing parking rows, keeping each source car.
    target=[(50,40,-187),(50,114,-198),(50,195,-197),(44,336,-204),
            (55,115,-90),(49,-286,-98),(45,-256,12),(44,448,-195),(55,15,-111),
            (50,-235,-189),(56,181,-142),(46,-378,-97),(47,-153,100),(44,390,-193)]
    cand=[]
    for i,(k,x,y) in enumerate(target):
        l=streets[k][0];q=l.project(Point(x,y));p,ang,w=station(k,x,y)
        side=np.sign(turn([x-p[0],y-p[1]],-ang)[1]) or 1
        for a in range(-5,6):
            pt=l.interpolate(max(.1,min(l.length-.1,q+a*6.29)))
            mid,ang,w=station(k,*pt.coords[0])
            center=mid+turn([0,side*(w/2+1.88)],ang)
            bound=localbox(*center,5.92,3.2,ang)
            if sh.intersects(banned,bound) or bound.distance(asphalt)>.51:continue
            corners=turn([[-2.9,-1.52],[-2.9,1.52],[2.9,-1.52],[2.9,1.52],[0,0]],ang)
            u,v=corners.T
            z=h(*(corners+center).T)
            qfit=np.linalg.lstsq(np.column_stack([u,v,np.ones(5)]),z,rcond=None)[0]
            err=np.max(np.abs(z-(corners@qfit[:2]+qfit[2])))
            slope=np.linalg.norm(qfit[:2])
            cost=20*err+21*slope+.22*abs(a)+1.32*(i>=7)
            if slope<.087 and err<.135:
                cand.append((cost,i,a,bound,center,ang,side,qfit))
    chosen=[]
    for item in sorted(cand,key=lambda c:c[0]):
        cost,i,a,g,center,ang,side,fit=item
        if any(g.distance(other[3])<.08 for other in chosen):continue
        chosen.append(item)
        if len(chosen)==27:break
    print('bays',len(cand),len(chosen),[(i,a) for cost,i,a,*_ in chosen])
    assert len(chosen)==27
    cars=sorted(k for k in obj if k.startswith('car'))
    # Assignment minimises displacement without changing any vehicle asset or scale.
    from scipy.optimize import linear_sum_assignment
    distances=np.array([[np.linalg.norm(np.array(obj[k]['p'][:2])-c[4]) for c in chosen] for k in cars])
    solve=linear_sum_assignment(distances)
    return [dict(key=cars[i],xy=chosen[j][4],angle=chosen[j][5],side=chosen[j][6],plane=chosen[j][7]) for i,j in zip(*solve)]
def cut_surface(g,tin,tree,offset):
    parts=sh.get_parts(g)
    si,ids=tree.query(parts,predicate='intersects')
    pieces=sh.intersection(sh.polygons(tin[ids,:,:2]),parts[si])
    polys=sh.get_parts(pieces)
    polys=polys[sh.area(polys)>1.e-5]
    tris=sh.get_parts(sh.constrained_delaunay_triangles(polys))
    tris=sh.orient_polygons(tris[sh.area(tris)>2.e-6],exterior_cw=False)
    raw=sh.get_coordinates(tris).reshape(-1,4,2)[:,:3,:].reshape(-1,2)
    xy,iv=np.unique(raw.round(5),axis=0,return_inverse=True)
    f=iv.reshape(-1,3)
    v=np.column_stack([xy,h(*xy.T)+offset]).astype(np.float32)
    a,slopes,p=areaslope(v,f)
    keep=a>2.e-6
    return v,f[keep].astype('i')
if __name__=='__main__':
    h=get_h()
    print('stair',np.round(h(*np.array([(-111.,y) for y in np.linspace(-185.45,-179.75,9)]).T),3))
    cars=lots(h)
    dump(D/'bays.json',cars)
    dump(D/'extra_steps.json',extra_steps)
    tsp=m[ter][m[ter+'__tri']].astype(float)
    tree=sh.STRtree(sh.polygons(tsp[:,:,:2]))
    baypoly=merged([localbox(*c['xy'],6.21,3.96,c['angle']) for c in cars]).difference(asphalt)
    out={}
    for k,g in [('P07_Connections',patch),('P07_Bays',baypoly)]:
        v,f=cut_surface(g,tsp,tree,.074 if k.endswith('Connections') else .056)
        out[k]=v;out[k+'__tri']=f
        a,s,p=areaslope(v,f);hot=np.argsort(-a*(s-.24))
        print(k,len(v),round(sum(a)),round(np.sum(a[s>.18]),2),p[hot[:3]].round(2).tolist(),s[hot[:3]].round(2))
    np.savez_compressed(D/'details.npz',**out)
