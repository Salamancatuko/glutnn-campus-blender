"""Postprocess the one individual whose lateral trunk intersects the double rail.
Use the next free verge station without re-seeding unrelated planting."""
from seat9 import *
from scipy.spatial import cKDTree
def adjust():
    report=read(OUT/'landscape.json')
    out=report['props'];key='Tree_St_0401'
    xy=np.array([60.95,5.15])
    tree=np.r_[xy,float(height9(xy)[0])-.096]
    occ=np.load(TEMP9/'plants9.npz')
    inst=np.vstack([occ[k][:,:2]for k in occ if k.endswith(('Canopy','Copse','Brush'))])
    other=np.array([out.get(k,v)[:2]for k,v in props.items() if k!=key])
    assert cKDTree(np.vstack([inst,other])).query(xy)[0]>3.4
    active=read_shapes('active')
    safe=merge([hard,*active.values()])
    assert Point(xy).distance(safe)>1.7 and Point(xy).distance(facade)>8.
    foot=np.load(TEMP9/'root_rings.npz')[key]+tree
    sinkage=max(0.,.024+np.max(foot[:,2]-height9(foot[:,:2])))
    tree[2]-=sinkage
    roots=read(OUT/'root_fit.json')
    assert key in roots['changes'] and sinkage>0
    roots['changes'][key]=float(sinkage)
    roots['max_depth']=max(roots['changes'].values())
    out[key]=tree
    row=next(t for t in report['relocations']if t['key']==key)
    row['to']=tree;row['dist']=np.linalg.norm(xy-props[key][:2])
    report['max_distance']=max(r['dist'] for r in report['relocations'])
    log(key,tree,'grade correction',sinkage)
    save(OUT/'landscape.json',report);save(OUT/'root_fit.json',roots)
if __name__=='__main__':adjust()