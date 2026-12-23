from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

from walk8 import stand, surface_height
def tops():
    # Ray only against finished surfaces, no parapets, rails, balconies or the underside.
    seed=stand()
    for o in B.objects:
        if o.type!='MESH' or o.hide_render:continue
        s=re.sub('^P06[56]_','',o.name).split('_')[0]
        if s not in build or s in ['B01'] or o.name.startswith('P06_Trim'):continue
        cap=build[s]['base_z']+(4.04 if s=='D03' else .55 if s.startswith('A') else 4.35 if s in ('B02a','B02b') else .77)
        v=world(o);t=triangles(o);mesh=o.data
        mi=np.empty(len(t),'i');mesh.loop_triangles.foreach_get('material_index',mi)
        pick=np.array([bool(m and (m.name in ['MAT_Track_Red','MAT_Stone_BaseGray'] if s=='D03' else m.name.startswith(('MAT_Stone_','MAT_Plaza_','MAT_Concrete_')))) for m in mesh.materials])
        a,b,c=v[t].transpose(1,0,2)
        n=np.cross(b-a,c-a)
        valid=(n[:,2]>.000002)&(np.max(v[t,2],1)<cap+.001)&pick[mi]
        if valid.any():seed.append((o.name,BVHTree.FromPolygons(v.tolist(),t[valid].tolist(),all_triangles=True)))
    return seed
def floor(geo,x,y,cap=95.,skip=()):
    return max(((q.z,k) for k,t in geo if k not in skip and (q:=t.ray_cast((x,y,cap),(0.,0.,-1.))[0]) is not None),default=(-200,''))
def analyse(geo,key,x,y,r,z,t,length,width):
    a=math.radians(r)
    u,v=math.cos(a),math.sin(a)
    traces=[]
    for off in [0.,width,-width]:
        out=[]
        for i in np.arange(t+.234,length,.075):
            m,n=x+off*u+i*v,y+off*v-i*u
            cap=z+(.38 if key!='C05N' else 4.55)
            h,k=floor(geo,m,n,cap)
            out.append([round(float(i),4),round(h,4),k,round(m,4),round(n,4)])
        traces.append(out)
    return traces
def brief(data,z):
    z=float(z)
    changes=[];gaps=[]
    for line in data:
        a=np.array([z]+[p[1] for p in line])
        jm=np.abs(np.diff(a))
        changes.append((round(float(jm.max()),3),line[int(jm.argmax())][0],line[int(jm.argmax())][2]))
        gaps.append(round(sum(v[2]==ter for v in line)*.075,2))
    return dict(worst=max(changes),soil=max(gaps),atdoor=round(data[0][0][1]-z,3),threshold=[p[0][2] for p in data])
def routes():
    d=read(D/'doors.json');out={}
    for key,r in d['entries'].items():
        out[key]=(r['x'],r['y'],r['r'],r['z'],r['depth'],dict(C01east=7.,C02=12.,C03=5.,C04=3.35,C04b=3.5,C07=10.,C05N=15.,C09=15.,C10main=3.5,C12=4.1,C13=3.26,C14=11.,C15=10.,B02aE=19.,D01=10.).get(key,3.35),.65)
    for key,x,y,r,z,w,h in d['glazing']:
        out[key]=(x,y,r,z,0.,(dict(A01S=11.,A01N=5.,A02S=20.,A02N=4.,A05N=10.,A07N=10.,A04N=10.,LibraryN=12.,AdminS=24.,CanteenS=9.,B03S=8.,B04S1=4.,B04S2=4.,B03W=18.).get(key,13. if key.endswith('S') else 6.)),.65)
    return out
if __name__=='__main__':
    g=tops();summary={};full={}
    for k,parameters in routes().items():
        traces=analyse(g,k,*parameters);full[k]=traces
        info=brief(traces,parameters[3]);summary[k]=info
        if abs(info['atdoor'])>.04 or info['worst'][0]>.195 or info['soil']>.45:
            log(k,'door',info['atdoor'],'jump',info['worst'],'soil',info['soil'])
    save(D/('traces_'+args()[0]+'.json'),dict(source=sha(B.filepath),summary=summary,full=full))