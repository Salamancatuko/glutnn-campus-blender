"""Correct two coincident roof surfaces on the verified P07 copy. Run on backup 08 only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
from bridge_probe import caps
name='campus_phase07_optimized'
src=M/'backups/phase07/08_before_bridge'/(name+'.blend')
previous=sha(src)
assert Path(B.filepath).resolve()==src.resolve() and not scene.get('P07_bridge_lift')
assert previous==read(D/'pre_bridge_model.json')['sha256']==sha(M/(name+'.blend'))
obj=get('B02a_Library')
a=coords(obj)
ids=caps()
b=coords(obj)
assert np.flatnonzero(np.any(a!=b,axis=1)).tolist()==ids
assert np.array_equal(a[:,:2],b[:,:2])
assert np.allclose(b[ids,2]-a[ids,2],.055,atol=1e-6)
delta=dict(previous=previous,object=obj.name,indices=ids,lift=.055,old_z=a[ids,2],new_z=b[ids,2])
save(D/'bridge_delta.json',delta)
scene['P07_bridge_lift']=.055
meta=read(D/'pre_bridge_model.json')
checkpoint(name,dict(source_digest=previous,surface_fit=meta['surface_fit'],library_bridge=delta))