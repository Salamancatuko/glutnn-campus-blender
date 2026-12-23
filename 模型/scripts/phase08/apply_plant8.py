from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

import edges8
from leafdim8 import fields
def apply_plants():
    old=np.load(D/'scatter.npz');a=np.load(D/'foliage_attr.npz');p=np.load(D/'plant_fit.npz')
    d=read(D/'plant_review.json')
    for k in old.files:
        o=get(k)
        assert np.array_equal(a[k],fields(o)) and np.array_equal(coords(o),old[k])
        assert p[k].shape==old[k].shape and np.isfinite(p[k]).all()
        if not np.array_equal(p[k],old[k]):update(o,p[k])
    v=p['P08_Border_Shrub']
    o=fetch('P08_Border_Shrub','P08 • Planting');o.data.vertices.add(len(v));update(o,v[:,:3])
    for j,label in enumerate(['Scale','Yaw','Slope']):
        attr=o.data.attributes.new('P06'+label,'FLOAT','POINT')
        attr.data.foreach_set('value',np.ascontiguousarray(v[:,j+3]))
    o.data.update()
    o.modifiers.new('Border plants','NODES').node_group=get('GN_Shrub').modifiers[0].node_group
    for k,v in d['props'].items():
        o=get(k)
        mat=o.matrix_world.copy();mat.translation=V(v)
        o.matrix_world=mat
        if k.startswith('Lamp_'):
            get('Warm_'+k).location=mat@V((.64,0.,5.35))
    C.view_layer.update()
    return d
def main():
    input_hash=sha(B.filepath);assert input_hash==read(H/'02_before_landscape/checksums.json')['original'].lower()
    import passages8
    import finish8
    edges8.run();passages8.run();finish8.run();p=apply_plants()
    scene['P08_site']='Local pedestrian survey | 720yun | 31 building roots | eye 1.62 m'
    log('plant points',p['retained'],'moves',p['moved'])
    if 'test' not in args():write_file('campus_phase08_pedestrian',dict(seed=input_hash,fit=sha(D/'plant_fit.npz'),joins=sha(D/'joins.npz'),annex=sha(D/'annex.npz'),additional=sum(p['borders'].values())))
if __name__=='__main__':main()