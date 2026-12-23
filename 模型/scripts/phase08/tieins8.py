"""Fit the final centimetres between each porch, stair and path. No road mesh changes."""
from local8 import *
from pave8 import clean,exact,parts,tris,triangles2,plus,flatten,slope
from shapely import affinity as af
import pave8 as pa
def wire(k):
    p,t=layer(k)
    return clean(sh.union_all(sh.polygons(p[t,:2])))
def write(k,p,t,mat='concrete_plaza',mode='new',drop=.21):
    assert np.isfinite(p).all()
    a,s,c=slope(p,t)
    output[k]=p;output[k+'__tri']=t
    props[k]=dict(mat=mat,mode=mode,drop=drop,vertices=len(p),area_m2=float(a.sum()),peak=float(max(s[a>.001],default=0)),steep=float(sum(a[s>.18])))
    if props[k]['steep']>.001:
        print(k,round(props[k]['steep'],2),np.round(c[s>.18].mean(0),2),flush=True)
def slab(k,g,z,mat='concrete_plaza',drop=.32):
    g=clean(g)
    p,t=flatten(exact(g),lambda x,y:np.zeros_like(x)+z)
    write(k,p,t,mat,drop=drop)
    extra.append(g)
def localcut(poly):
    # Cut on the original TIN. Query only triangles in the neighbourhood.
    i=idx.query(poly,predicate='intersects')
    return triangles2(np.concatenate([tris(p) for p in sh.intersection(faces[i],poly) if p.area>2e-7]))
def trim(k,poly,mat,dz):
    v,t=layer(k);a=sh.polygons(v[t,:2]);mask=sh.intersects(a,poly)
    q=triangles2(np.concatenate([v[t[~mask],:2],*[tris(p) for p in sh.difference(a[mask],poly) if p.area>2.e-7]]))
    p,t=flatten(q,lambda x,y:h(x,y)+dz)
    write(k,p,t,mat,'reuse')
def teach(road):
    wings=[]
    for k,x,y,r,z,w,hh in read(D/'doors.json')['glazing']:
        if not k.startswith('A0') or k[:3] in ('A01','A02'):continue
        deep=3.82 if k.endswith('N') else 4.47
        # Well evidenced wide concrete thresholds at #3 and #4. The other bays retain their brick.
        broad=k in ('A05S','A06S')
        lo=(2.01 if k.endswith('N') else 2.69)
        span=6.94 if broad else 3.72 if k.endswith('N') else 4.38
        d=9.74 if broad else deep
        g=af.rotate(box(x-span,y-d,x+span,y-lo),r,origin=(x,y))
        if broad:
            g=g.union(box(x-6.45,y-7.65,x+6.45,y-2.55))
            g=g.union(af.rotate(box(x-4.42,y-3.5,x+4.42,y-2.45),r,origin=(x,y)))
        wings.append(g)
    q=clean(plus(wings).difference(road))
    v,t=flatten(localcut(q),lambda x,y:h(x,y)+.074)
    write('P08_Floor_A_Aprons',v,t)
    extra.append(q)
    return q
def feet(road):
    # End the widened foot of each stair exactly at the existing pavement or road edge.
    for key,a,b,w,z,L in [('C14',-91.,156.42,4.38,15.15,1.16),('C15',-131.,99.2,7.75,11.395,1.64),
                           ('B03_S',440.,-177.92,5.92,3.207,3.02),('B04_S',536.,-156.5,4.36,3.86,2.10)]:
        tail=3.92 if key=='B03_S' else 3.8 if key=='B04_S' else 5.5 if key=='C15' else 3.9
        g=Polygon([(a-w/2,b),(a+w/2,b),(a+w/2,b-.42),(a+tail/2,b-L-.28),(a-tail/2,b-L-.28),(a-w/2,b-.42)])
        g=clean(g.difference(road))
        # Intersect at the changes in longitudinal grade, leaving the whole first edge level.
        def height(x,y):
            A=np.clip((b-y-.09)/(L-.09),0.,1.)
            return z*(1.-A)+(h(x,y)+.074)*A
        strips=[box(a-5,low,a+5,hi).intersection(g) for low,hi in zip([b-L-.5,b-L,b-.09],[b-L,b-.09,b+.1])]
        v,t=flatten(np.concatenate([localcut(a) for a in strips if not a.is_empty]),height)
        write('P08_Floor_Lower_'+key,v,t)
        extra.append(g)
def west(road):
    # Fit a short upper branch to the sloping street, leaving a verge to its east.
    clip=box(114.04,-.716,118.31,2.19).union(box(116.365,-1.93,118.31,-.703))
    g=box(114.48,.613,116.30,2.10).difference(road)
    def z(x,y):
        ymax=1.61+.185*(x-115.27)
        s=np.clip((y-.613)/(ymax-.613),0.,1.)
        return (1.-s)*6.904+s*(h(x,ymax)+.065)
    v,t=flatten(localcut(g),z)
    write('P08_Floor_WestBranch',v,t,drop=.57)
    extra.append(g)
    g=box(116.37,-1.88,118.31,-.715)
    v,t=flatten(localcut(g),lambda x,y:6.154+.027*(x-116.37))
    write('P08_Floor_WestSlip',v,t)
    extra.append(g)
    extra.append(box(114.42,-.715,116.36,.613))
    return clip
def edges():
    # Angled entrance porches overhang the old rectangular heads of the southern steps.
    # Stop slabs at the underside of the stone coping and follow the direction of each portico.
    slab('P08_Floor_B03_S',Polygon([(434.54,-175.19),(445.57,-175.19),(445.57,-171.05),(434.54,-174.00)]),4.079,'concrete_plaza',1.48)
    props['P08_Floor_B03_S']['mode']='reuse'
    slab('P08_Floor_B04_S',Polygon([(532.75,-144.475),(540.2,-144.475),(540.2,-139.28),(532.75,-141.99)]),8.489,'concrete_plaza',1.76)
    props['P08_Floor_B04_S']['mode']='reuse'
    slab('P08_Floor_C13_Rim',box(-174.525,175.01,-173.99,177.08),17.205,drop=1.1)
    # Ends of two basketball court flights and two narrow high paths beside the pond.
    slab('P08_Floor_CourtW',box(-250.32,88.798,-245.68,89.13),11.524,drop=.43)
    slab('P08_Floor_CourtE',box(-215.31,89.518,-210.69,89.77),11.524,drop=.43)
    slab('P08_Floor_PondW',box(129.10,56.66,130.001,59.34),16.477,drop=.34)
    slab('P08_Floor_PondS',box(178.64,38.72,181.36,39.28),10.916,drop=.34)
def xiuya():
    k='P08_Floor_Xiuya';v,t=layer(k)
    g=wire(k)
    def apron(x,y):
        # Raise the centre gently from the existing south road edge to an even 16.00 datum.
        m=np.minimum(np.clip((x-56.52)/4.45,0.,1.),np.clip((77.54-x)/4.46,0.,1.))
        sy=36.11-(x-58.4)*.08/17.4
        q=np.clip((y-sy-.025)/(41.39-sy-.025),0.,1.)
        z=h(x,y)+.081
        return z+(16.-z)*q*m
    v,t=flatten(np.concatenate([localcut(g.intersection(box(a,35,b,42))) for a,b in [(56.,60.97),(60.97,73.08),(73.08,78.)]]),apron)
    write(k,v,t,'concrete_plaza','reuse',.70);extra.append(g)
def main():
    global faces,idx,h,output,extra,props
    output={};props={};extra=[]
    v,t=layer(ter);h=grid(v,t)
    faces=sh.polygons(v[t,:2]);idx=sh.STRtree(faces)
    road=plus([pa.footprint(k) for k in ['Env_Road_Campus','Env_Road_MainAxis','Env_Road_Secondary','Env_Road_Primary','Env_Road_Tertiary','Env_Road_SidewalkCurbs']])
    a=teach(road);feet(road);edges()
    stop=plus([*extra,west(road)])
    for k,mat,dz in [('P07_Footways','concrete_plaza',.074),('P07_Entry_Terraces','plaza_red_brick',.075),('P08_Floor_Walks','concrete_plaza',.074)]:
        trim(k,stop,mat,dz)
    xiuya()
    g=plus(extra+[sh.from_wkt(read(D/'plan.json')['hardscape']),*[box(*p) for p in read(D/'canteen.json')['occupied']]])
    save(D/'joins.json',dict(geometry=props,hardscape=sh.to_wkt(g,rounding_precision=5),teaching=sh.to_wkt(a,rounding_precision=5)))
    np.savez_compressed(D/'joins.npz',**output)
    log('ties',len(props),'new aprons',a.area,'hardscape',g.area)
if __name__=='__main__':main()