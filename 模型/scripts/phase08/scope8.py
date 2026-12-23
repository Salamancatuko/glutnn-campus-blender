"""Conservative camera window test for final two local edge changes; include adjacent triangles."""
from paths8 import *
import itertools
def affected():
    snapshot=H/'07_before_surface_fit'
    old=snapshot/D.relative_to(R)
    a,b=[np.load(folder/'annex.npz') for folder in (old,D)]
    keys=list(a.files);ter='Campus_Terrain_Graded'
    assert {k for k in keys if not np.array_equal(a[k],b[k])}=={ter}
    assert set(b)-set(a)=={'P08_Floor_PondW','P08_Floor_PondW__tri'}
    t=np.load(D/'survey.npz')[ter+'__tri']
    flags=np.any(a[ter]!=b[ter],1);assert flags.sum()==1
    v=t[np.any(flags[t],axis=1)]
    for label in ['plant_fit','paving','joins']:
        x,y=[np.load(f/(label+'.npz')) for f in (old,D)]
        assert set(x)==set(y) and all(np.array_equal(x[k],y[k])for k in x)
    assert read(old/'plant_review.json')['props']==read(D/'plant_review.json')['props']
    local={'B04':np.vstack([src[ter][np.unique(v)]for src in [a,b]]),
           'PondW':np.vstack([np.load(D/'joins.npz')['P08_Floor_PondW'],b['P08_Floor_PondW']])}
    views=read(D/'frozen.json')['cameras'];coverage={}
    for name,cam in views.items():
        M=np.linalg.inv(np.array(cam[:16]).reshape(4,4))
        visible=[]
        for site,xyz in local.items():
            verts=np.array(list(itertools.product(*zip(xyz.min(0)-3.0,xyz.max(0)+3.0))))
            x,y,r=(verts@M[:3,:3].T+M[:3,3]).T
            u=-r*.5*cam[-1]/cam[-2]
            if max(-r)>0 and min((x-u).min(),1)<=0 and (x+u).max()>=0 and (y-u*9/16).min()<=0 and (y+u*9/16).max()>=0:visible.append(site)
        coverage[name]=visible
    ids=[int(k[4:6]) for k,v in coverage.items() if v]
    if 1 in ids:ids.append(7)
    if 3 in ids:ids.append(8)
    f=read(old/'render_manifest.json')
    assert sha(snapshot/dest.name)==f['sha256']
    def visible_zones(origin,target,hfov,ratio):
        fwd=np.subtract(target,origin);fwd/=np.linalg.norm(fwd)
        right=np.cross(fwd,[0,0,1]);right/=np.linalg.norm(right)
        up=np.cross(right,fwd);slope=np.tan(np.radians(.5*hfov))
        sites=[]
        for site,xyz in local.items():
            corners=np.array(list(itertools.product(*zip(xyz.min(0)-4.5,xyz.max(0)+4.5))))-origin
            d=corners@fwd;u=slope*d;w=ratio*u
            x=corners@right;y=corners@up
            if max(d)>0 and min(x-u)<=0 and max(x+u)>=0 and min(y-w)<=0 and max(y+w)>=0:sites.append(site)
        return sites
    reframe={};reuse={}
    # Use original camera metadata and a 4.5 m margin around the changed patches.
    for label,pattern in [('patrol','patrol/*.json'),('pano','pano/*/pano_diff.json')]:
        reframe[label]={}
        for path in sorted(D.glob(pattern)):
            d=read(path)
            if label=='patrol':
                key=d['key'];keep=visible_zones(d['cam'],d['aim'],d['hfov'],.625)
            else:
                key=path.parent.name;rx,ry=d['panel_resolution'];keep=visible_zones(d['cam_pos'],d['target_pos'],d['fov_deg'],ry/rx)
            if keep:reframe[label][key]=keep
            else:
                file=path.with_suffix('.png').relative_to(D).as_posix()
                assert f['sha256_images'][file]==d['png'] and d['sha256']==f['sha256']
                reuse[file]=d['png']
    print('refresh',[(key,len(rows))for key,rows in reframe.items()])
    save(D/'last_coverage.json',dict(previous=f['sha256'],sha256=sha(dest),tested=coverage,refresh=sorted(ids),local_recheck=reframe,outside=reuse,
         prior_showcase={k:v for k,v in f['sha256_images'].items()if k.startswith('final/')}))
    print(coverage,ids)
if __name__=='__main__':affected()