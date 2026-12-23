"""Geometry consumers use local east/north coordinates; lengths are metres."""
from pathlib import Path
import numpy as np, json
import shapely as sh
from shapely import Polygon,Point,LineString,box
R=Path(__file__).resolve().parents[3]
D=R/'模型/renders/phase07'
M=R/'模型'
def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))
def dump(p,data):
    Path(p).write_text(json.dumps(data,ensure_ascii=False,indent=2,default=lambda x:x.tolist()),encoding='utf-8')
site=read(D/'site.json')
obj=read(D/'objects.json')
orig=np.load(D/'baseline.npz')
ter='Campus_Terrain_Graded'
specs={k:obj[k] for k in obj if k.startswith('Env_')}
buildings={b['id'].split('_')[0]:b for b in site['buildings']}
outline={k.split('_')[0]:sh.union_all([Polygon(p).buffer(0) for p in polys]) for k,polys in site['outlines'].items()}
fields={f['name'].split('_')[1]:f for f in site['fields']}
fieldpoly={k:Polygon(f['pts']).buffer(0) for k,f in fields.items()}
lakes=[Polygon(p) for p in site['lakes']]
oval=LineString([(-111.1,-136.2),(-111.1,-36.2)]).buffer(43.,quad_segs=24)
grid0=orig[ter].reshape(175,265,3)
x0,y0=grid0[0,:,0],grid0[:,0,1]
z0=grid0[:,:,2].astype(float)
world=read(R/'素材/references/sat_meta.json')
widths={'Primary':12.,'Secondary':9.,'Tertiary':6.5,'MainAxis':6.2,'Campus':5.2}
roads={}
for way in site['roads']:
    kind=way['highway']
    title={'residential':('MainAxis' if way['id'] in ('1534347540','1534347541') else 'Campus'),'construction':'Tertiary'}.get(kind,kind.title())
    for j,chain in enumerate(way['chains']):
        line=LineString(chain)
        if line.length>0:
            roads[way['id']+'-'+str(j)]=(line,widths[title],title)
roadpolys={k:l.buffer(w/2,cap_style='flat') for k,(l,w,t) in roads.items()}
pavement=sh.union_all(list(roadpolys.values()))
cols={'Env_Road_Primary':16, 'Env_Road_Secondary':12,'Env_Road_Tertiary':9,'Env_Road_MainAxis':9,'Env_Road_Campus':8,'Env_Huizhi_Paths':5,'Env_Feimeng_Walkway':4,'Env_Road_SidewalkCurbs':7,'Env_DoubleYellow_0':2,'Env_DoubleYellow_1':2,'Env_Road_LaneMarkings':2}
def strips(k, mesh=orig):
    nc=cols[k]
    xyz=mesh[k].reshape(-1,nc,3)
    s=mesh[k+'__tri'].min(1)//nc
    cuts=np.setdiff1d(np.arange(len(xyz)-1),s)+1
    return np.split(xyz,cuts)
def roadslope(xyz):
    cen=np.mean(xyz,axis=1)
    dis=np.linalg.norm(np.diff(cen[:,:2],axis=0),axis=1)
    delta=np.diff(cen[:,2])
    longi=delta/np.maximum(dis,.01)
    cross=np.abs((xyz[:,0,2]-xyz[:,-1,2])/np.maximum(np.linalg.norm(xyz[:,0,:2]-xyz[:,-1,:2],axis=1),.01))
    return dis,longi,cross,cen
def bilinear(x,y,arr=z0,X=x0,Y=y0):
    u=np.clip((np.asarray(x)-X[0])/(X[1]-X[0]),0,len(X)-1.00001)
    v=np.clip((np.asarray(y)-Y[0])/(Y[1]-Y[0]),0,len(Y)-1.00001)
    i=u.astype(int);j=v.astype(int)
    a=u-i;b=v-j
    return (arr[j,i]*(1-a)+arr[j,i+1]*a)*(1-b)+(arr[j+1,i]*(1-a)+arr[j+1,i+1]*a)*b
def osd(poly,xy):
    sh.prepare(poly)
    return np.where(sh.contains_xy(poly,*xy.T),-1.,1.)*sh.distance(sh.boundary(poly),sh.points(xy))
def roundtrip():
    print('grid',x0.min(),x0.max(),y0.min(),y0.max(),'roads',len(roads))
    for k,v in cols.items():
        sp=strips(k)
        vals=[roadslope(x) for x in sp]
        g=np.abs(np.concatenate([s[1] for s in vals]))
        c=np.concatenate([s[2] for s in vals])
        l=np.concatenate([s[0] for s in vals])
        print(k,len(sp),'km',round(l.sum()/1e3,2),'long 90/99/max%',np.round(np.quantile(g,[.9,.99,1])*100,1),'cross%',np.round(np.quantile(c,[.9,.99,1])*100,1),'m above 15%',round(l[g>.15].sum()))
    for id,(line,w,kind) in roads.items():
        p=np.array(line.coords)
        a,b=p[0],p[-1]
        hs=np.asarray([bilinear(*q) for q in p])
        print(id,kind[0],len(p),a.round().astype(int),b.round().astype(int),round(line.length),round(hs.min(),1),round(hs.max(),1))
if __name__=='__main__': roundtrip()
