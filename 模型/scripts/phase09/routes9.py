"""Regression of the 84 existing routes and new through-walks on reloaded meshes.
Three lines per approach, at most 81 mm apart along the path, also check headroom."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from kit8 import *
from traverse8 import tops,floor
from collections import defaultdict
def blockers():
    buckets=defaultdict(list)
    for o in B.objects:
        k=o.name
        if o.type!='MESH' or o.hide_render:continue
        if not (isbuild(k) or k.startswith(('P09_Guards','P09_Protect','P09_Stair','P06_Trim','P08_','P07_Retaining','P07_Terrace_Links','P07_D04','Env_Pad','Env_Sports_Courts','Env_Track_And_Pitch','SG_','Lamp_','Bench_','flag_','bins_','shed_','board_'))):continue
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
        delta=q-p;L=np.linalg.norm(delta)
        if L<.002:continue
        unit=delta/L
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

def enriched():
    h=tops()
    for o in B.objects:
        if o.type!='MESH' or o.hide_render:continue
        if o.name.startswith(('P09_Walk_','P09_Stair_','P09_Road_','P09_Light_','P09_Paving','P09_Stone_Joints','P09_Drain','P09_Entry_','Env_Road_Crosswalk','P07_D04_Crossing','Env_SpeedHumps')):
            v=world(o);t=triangles(o);t=t[:o.get('P09_top_triangles',len(t))]
            h.append((o.name,BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)))
    return h
def proposed():
    alignment=read(OUT/'alignment.json');routes=read(PRE/'route_final.json')['paths']
    prefix=list(routes)
    def add(k,pts,width=.86):
        routes[k]=dict(points=pts,width=width,cap=85.)
    for name,r in alignment['cross'].items():
        t=math.radians(r['angle'])
        p=np.array(r['xy']);v=np.array([-math.sin(t),math.cos(t)])
        add('X_'+name,[p+j*v*(r['width']/2+1.28) for j in [-1,1]],1.16)
    for k,s in alignment['walks'].items():
        if s['kind']=='sidewalk':add('W_'+k,s['points'])
    add('L_Gate',[(241.35,-206.3),(259.6,-206.45),(264.,-206.45)])
    add('L_Median',[(240.38,-129.42),(249.49,-129.52),(249.88,-129.58),(254.49,-129.58),(255.,-129.45),(264.86,-128.9),(269.,-126.65)])
    add('L_LakeBypass',[(239.8,-169.44),(244.97,-168.64),(264.15,-168.60)])
    add('L_Garden',[(250.5,-111.4),(250.55,-104.3),(250.50,-87.12)])
    add('L_Spur',[(196.,-23.),(217.,-23.),(224.2,-23.4),(229.,-21.2),(240.,-18.1)])
    add('L_West',[(193.,-64.9),(207.,-65.),(213.6,-64.4),(220.9,-60.8),(226.,-55.7),(226.,-49.)])
    add('L_Bank',[(154.5,6.05),(154.76,11.05),(154.24,14.96),(148.95,14.21),(148.48,19.08),(148.29,21.95)])
    add('L_Spine',[(67.,1.61),(67.,43.)])
    add('L_Pond',[(148.15,22.01),(158.14,23.48),(177.,28.55),(179.83,29.42),(180.,31.6)])
    add('L_C11',[(97.11,143.),(92.62,143.)])
    add('L_C04', [(-280.,-151.06),(-274.6,-150.2),(-269.,-149.2),(-262.,-148.2)])
    add('L_Cafe',[(-291.,-106.),(-280.,-106.),(-277.4,-107.2),(-271.1,-108.35),(-266.8,-109.5),(-227.,-110)])
    add('L_Gym',[(-185.,2.55),(-185.,6.96),(-186.0,10.8),(-189.,16.5),(-190.6,21.),(-192.4,25.)])
    add('L_ParkEast',[(482.,-178.),(487.,-174.),(491.9,-170.),(495.,-170.),(501.,-171.9)])
    add('L_Ridge',[(-198.,163.55),(-198.,159.7),(-198.,155.8),(-196.07,152.1),(-196.,146.7)])
    add('L_A03A04',[(25.95,-135.21),(25.95,-157.8)])
    add('L_A05A06',[(120.27,-133.),(119.9,-151.4),(118.85,-158.)])
    add('L_A07A08',[(205.,-136.),(205.,-150.7),(203.,-154.),(201.,-157.6),(200.8,-161.)])
    add('L_A02A03',[(36.72,-92.),(36.7,-98.),(31.,-99.),(27.8,-102.5),(26.,-106.9)])
    if 'C11Corner' in alignment['walks']:add('L_C11door',alignment['walks']['C11Corner']['points'])
    return routes,prefix
def run():
    tag=args()[0];r,base=proposed();out={};bad=[]
    if 'only' in args():r={k:v for k,v in r.items()if k in args()[2:]}
    if 'new' in args():r={k:v for k,v in r.items() if k not in base}
    h=enriched();obs=blockers()
    # Small local lists of nearby surfaces for ray queries.
    extents={k:np.array([list(get(k).matrix_world@V(pt)) for pt in get(k).bound_box])[:,:2] for k,_ in h}
    for k,s in r.items():
        xy=np.array(s['points']);lo=xy.min(0)-1;hi=xy.max(0)+1
        near=[(name,bvh) for name,bvh in h if np.all(extents[name].min(0)<hi)&np.all(extents[name].max(0)>lo)]
        d=route(k,s,near,obs);out[k]=d
        if d['gaps'] or d['low'] or d['jumps']:
            bad.append(k);log(k,'soil',len(d['gaps']),d['gaps'][:1],'jump',len(d['jumps']),d['jumps'][:1],'hit',len(d['low']),d['low'][:1])
    def stats(names):
        rows=[out[k]for k in names if k in out]
        return dict(total=len(rows),metres=sum(d['m'] for d in rows),count=sum(d['samples']for d in rows),bad=[k for k in bad if k in names],
                    max_step=max((d['steps_max']for d in rows),default=0))
    rec=dict(**logsrc(),paths=r,reports=out,original=stats(base),new=stats(set(r)-set(base)),issues=bad)
    save((OUT if tag in ('after','before') else TEMP9)/('paths_'+tag+'.json'),rec)
    log('total',len(out),len(bad),bad)
if __name__=='__main__':run()