"""Measure the reloaded vehicle decks. Export the actual evaluated gate pose
and local low obstructions for an independent swept footprint check."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from kit8 import *
def build_grid():
    names=['Env_Road_'+s for s in ('Campus','MainAxis','Tertiary','Primary','Secondary')]+['P09_Road_Returns','P09_Road_ApronJoint','SG_Apron_Plaza']
    h=[]
    for k in names:
        o=get(k);v=world(o);t=triangles(o);t=t[:o.get('P09_top_triangles',len(t))]
        h.append((k,BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)))
    return h
def obstacles():
    dg=C.evaluated_depsgraph_get()
    low={}
    for o in B.objects:
        if o.type!='MESH' or o.hide_render or o.name in ['SG_Apron_Plaza','SG_Yellow_Grid']:continue
        if not o.name.startswith(('SG_','Lamp_','P09_Guards','Bench_','bins_','Env_Pad','P07_Retaining','P09_Stair','board_','shed_','P08_Stair','flag_','car0','car1','car2')):continue
        if not o.name.startswith(('SG_','P0','Env_')) and (not 238.<o.location.x<268 or not -255<o.location.y<-195):continue
        ob=o.evaluated_get(dg)
        if not len(ob.data.polygons):continue
        v=world(ob);t=triangles(ob)
        faces=v[t]
        ok=np.all(faces.min(1)<np.array([269.,-202.,2.32]),axis=1)&np.all(faces.max(1)>np.array([238.,-250.,.201]),axis=1)
        if ok.any():low[o.name]=faces[ok]
    k='SG_Gate_West'
    low['closed']=world(get(k))[triangles(get(k))]
    np.savez_compressed(TEMP9/'gate_meshes.npz',**low)
    log('gate low geometry',{k:len(t) for k,t in low.items()})
def sample(h,x,y):
    return max(((p.z,name)for name,bvh in h if (p:=bvh.ray_cast((x,y,120),(0,0,-1),255)[0]) is not None),default=(math.nan,''))
def run():
    C.view_layer.update()
    controls=read(OUT/'centerlines.json');h=build_grid();out={};gaps=[];jumps=[];terminal=[]
    for k,d in controls.items():
        xy=np.array(d['xy']);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
        t=np.linspace(0.,s[-1],1+int(math.ceil(s[-1]/.44)))
        xs,ys=[np.interp(t,s,xy[:,i])for i in [0,1]]
        a=np.column_stack([xs,ys])
        u=np.gradient(a,axis=0);u/=np.linalg.norm(u,axis=1)[:,None]
        traces=[];grade=[]
        for shift in (0.,-.82,.82):
            path=a+shift*np.column_stack([-u[:,1],u[:,0]])
            z=np.array([sample(h,x,y)[0]for x,y in path])
            # Terminal control points on flat caps can be outside the centimetre
            # snapped edge. Retain the raw misses and explicitly verify 20 mm in.
            for i,side in [(0,1),(-1,-1)]:
                if not np.isfinite(z[i]):
                    x,y=path[i]+u[i]*side*.020
                    value,source=sample(h,x,y)
                    if np.isfinite(value):
                        terminal.append(dict(id=k,offset=shift,x=path[i,0],y=path[i,1],inside=[x,y],surface=source))
                        z[i]=value
            bad=np.flatnonzero(~np.isfinite(z))
            for i in bad:gaps.append([k,shift,*path[i]])
            dh=abs(np.diff(z))
            for i in np.flatnonzero(dh>.091):jumps.append([k,shift,*path[i],dh[i]])
            if not shift:
                grade=(np.abs(z[3:]-z[:-3])/(t[3:]-t[:-3])).tolist()
            traces.append(dict(offset=shift,count=len(z),gaps=len(bad),largest_adjacent_change=float(np.nanmax(dh))))
        out[k]=dict(length=s[-1],section_count=len(t),traces=traces,grade_3_steps=float(np.nanmax(grade)))
    obstacles()
    report=dict(**logsrc(),centerlines_sha256=sha(OUT/'centerlines.json'),lines=out,total=len(out),samples=sum(row['section_count']*3 for row in out.values()),
        length=sum(row['length']for row in out.values()),local=sum(row['length']for k,row in out.items()if int(k)<100),
        gaps=gaps,jumps=jumps,max_interval=.44,terminal_inset_m=.02,terminal_inset_samples=terminal)
    log('sections',report['total'],report['length'],report['samples'],'gaps',len(gaps),gaps[:2],'jumps',len(jumps),jumps[:2])
    save(OUT/('drive_'+args()[0]+'.json'),report)
if __name__=='__main__':run()