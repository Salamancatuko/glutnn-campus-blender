"""Use P09's original deck survey, then check P10 obstructions in vehicle space.
The historical phase09 output directory is never used as a write target.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths10 import *
import drivescan9 as drive
import bpy
from walk10 import bvh,V
from collections import defaultdict
def inspect(tag):
    d=T/'driving';d.mkdir(exist_ok=True)
    shutil.copyfile(P/'centerlines.json',d/'centerlines.json')
    drive.OUT=d
    drive.obstacles=lambda:None
    drive.run()
    path=d/('drive_'+tag+'.json')
    data=js(path);out=[];count=0
    assert data['sha256']==sha(bpy.data.filepath) and data['total']==45 and not data['gaps'] and not data['jumps']
    cell=defaultdict(list)
    for o in bpy.data.objects:
        if not o.name.startswith('P10_') or o.type!='MESH' or o.hide_render:continue
        corners=np.array([list(o.matrix_world@V(i))for i in o.bound_box])
        low=corners.min(0);high=corners.max(0)
        tree=bvh(o)
        for a in range(math.floor((low[0]-.3)/12),1+math.floor((high[0]+.3)/12)):
            for b in range(math.floor((low[1]-.3)/12),1+math.floor((high[1]+.3)/12)):cell[a,b].append((o.name,tree,low,high))
    surfaces=drive.build_grid()
    for k,v in js(d/'centerlines.json').items():
        xy=np.asarray(v['xy']);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
        xs,ys=[np.interp(np.linspace(0.,s[-1],1+int(math.ceil(s[-1]/.206))),s,xy[:,i])for i in [0,1]]
        center=np.c_[xs,ys];u=np.gradient(center,axis=0);u/=np.linalg.norm(u,axis=1)[:,None]
        for shift in (0.,-.47,.47,-.936,.936):
            prior=None
            for x,y in center+shift*np.column_stack([-u[:,1],u[:,0]]):
                key=(math.floor(x/12),math.floor(y/12))
                if key not in cell:prior=None;continue
                z=drive.sample(surfaces,float(x),float(y))[0]
                if not math.isfinite(z):prior=None;continue
                count+=1
                for name,tree,lo,hi in cell[key]:
                    if x+.24<lo[0] or x-.24>hi[0] or y+.24<lo[1] or y-.24>hi[1] or z+2.46<lo[2] or z+.09>hi[2]:continue
                    p=tree.ray_cast((x,y,z+.108),(0,0,1),2.336)[0]
                    if p is None and prior:
                        diff=V((x,y,z))-prior
                        if diff.length>.00001:
                            for h in (.18,.59,1.09,1.77,2.328):
                                p=tree.ray_cast(prior+V((0,0,h)),diff.normalized(),diff.length)[0]
                                if p is not None:break
                    if p is not None:out.append([k,shift,name,*list(p)])
                prior=V((x,y,z))
    data['changes_clearance']=dict(count_nearby=count,spacing=.206,offsets=[-.936,-.47,0,.47,.936],above_deck=[.108,2.444],hits=out)
    save(T/path.name,data)
    say('Driving surfaces',data['total'],data['samples'],'nearby checks',count,'obstructions',len(out),out[:2])
    assert not out
if __name__=='__main__':inspect(args()[0])
