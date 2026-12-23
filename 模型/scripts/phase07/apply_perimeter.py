"""Join the existing horizon to the new TIN. Preserve XY and topology. Local, C1 falloff outside."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from perimeter import *
name='campus_phase07_optimized'
src=M/'backups/phase07/09_before_perimeter'/(name+'.blend')
prev=sha(src)
assert prev==read(D/'pre_rim/campus_phase07_optimized.json')['sha256']
assert Path(B.filepath).resolve()==src.resolve() and not scene.get('P07_perimeter')
C.view_layer.update()
A,F,E=geometry()
assert len(E)==len(A)==876
obj=next(o for o in B.objects if o.name.startswith('Backdrop |'))
old=coords(obj);new=old.copy()
assert len(old)==74*len(A) and np.array_equal(new[:876],A)
# Maintain each original ridge. Taper to zero within five abutting strips, following ring spacing.
j=np.arange(74,dtype='d')
dist=7*j+.71*j*j
t=np.minimum(dist/dist[5],1.)
w=1-3*t*t+2*t*t*t
new[:,2].reshape((74,-1))[:]=old[:,2].reshape((74,-1))+np.outer(w,F[:,2].astype('d')-A[:,2])
new[:876]=F
assert np.array_equal(new[5*876:],old[5*876:]) and np.array_equal(old[:,:2],new[:,:2])
def stamp(a,b):
    i=np.flatnonzero(a[:,2]!=b[:,2])
    return np.stack((i,a[i,2],b[i,2]),axis=1)
changes={obj.name:stamp(old,new)}
before=collider([obj.name])
update(obj,new)
after=collider([obj.name])
assert np.array_equal(coords(obj)[:876],F)
def boundary(o):
    edges=Counter(e for p in o.data.polygons for e in p.edge_keys)
    v=coords(o)
    lookup={tuple(x):i for i,x in enumerate(F)}
    return {tuple(sorted((lookup[tuple(v[a])],lookup[tuple(v[b])]))) for (a,b),n in edges.items() if n==1 and tuple(v[a]) in lookup and tuple(v[b]) in lookup}
target={tuple(sorted((i,(i+1)%876))) for i in range(876)}
assert boundary(obj)==boundary(get(ter))==target
log('paired',len(target),'edges')
shift={}
for o in B.objects:
    if o.type!='MESH' or not o.name.startswith(('GN_', 'P07_Live_')):continue
    if not o.modifiers or not any(m.type=='NODES' for m in o.modifiers):continue
    assert np.allclose(np.array(o.matrix_world),np.eye(4))
    a=coords(o);b=a.copy()
    x,y,z=a.T
    k=np.flatnonzero(((x<=-585.)|(x>=735.)|(y<=-390.)|(y>=480.)) & (abs(x-75.)<716.) & (abs(y-45.)<491.))
    for i in k:
        z0=hit(before,x[i],y[i],np.nan);z1=hit(after,x[i],y[i],np.nan)
        assert np.isfinite(z0+z1)
        if abs(z1-z0)<.00005:continue
        b[i,2]=float(z[i])+z1-z0
        assert abs((b[i,2]-z1)-(z[i]-z0))<.0001
    q=stamp(a,b)
    if len(q):
        log('root contact',o.name,len(q))
        changes[o.name]=q
        update(o,b)
        shift[o.name]=len(q)
C.view_layer.update()
dz=F[:,2]-A[:,2]
audit=dict(source=prev,object=obj.name,paired_edges=len(target),initial_gap_max_m=float(np.abs(dz).max()),changed_over_mm=int((abs(dz)>.001).sum()),final_gap_max_m=float(np.abs(coords(obj)[:876]-F).max()),inner_vertices_changed=len(changes[obj.name]),rings=5,total_rings=74,roots_adjusted=shift)
log('checked',audit)
if sys.argv[-1]=='commit':
    assert prev==sha(M/(name+'.blend'))==sha(M/'campus_final_master.blend')
    np.savez_compressed(D/'perimeter_edits.npz',**changes)
    audit['delta_sha256']=sha(D/'perimeter_edits.npz')
    save(D/'perimeter_patch.json',audit)
    scene['P07_perimeter']=audit['delta_sha256']
    meta=read(D/'pre_rim/campus_phase07_optimized.json')
    checkpoint(name,dict(source_digest=prev,surface_fit=meta['surface_fit'],library_bridge=meta['library_bridge'],perimeter=audit))
