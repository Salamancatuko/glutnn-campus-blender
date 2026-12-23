"""Last-pass adjustments from visual and triangle intersection tests."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
check('campus_phase07_landscape')
plan=read(D/'polish_plan.json')
assert sha(B.filepath)==plan['source']==read(M/'backups/phase07/04_before_validation/checksums.json')['original'].lower()
for item in plan['shifts']:
    o=get(item['key'])
    if o.name.startswith(('P07_Live_','GN_')):
        vert=o.data.vertices[item['i']]
        assert np.linalg.norm(np.array(vert.co)-item['old'])<.002
        vert.co=item['xyz']
    else:
        assert np.linalg.norm(np.array(o.location)-item['old'])<.002
        o.location=item['xyz']
for k in set(q['key'] for q in plan['shifts']):get(k).data.update()
v=np.asarray(plan['trees'],'f')
o=fetch('P07_Live_Shelterbelt','P06_Native_planting');o.data.vertices.add(len(v))
update(o,v[:,:3])
for j,label in enumerate(['Scale','Yaw','Slope']):
    a=o.data.attributes.new('P06'+label,'FLOAT','POINT')
    a.data.foreach_set('value',np.ascontiguousarray(v[:,j+3]))
o.data.update()
o.modifiers.new('Live plants','NODES').node_group=get('GN_Canopy').modifiers[0].node_group
C.view_layer.update()
scene['P07_registration']='Immutable raw DEM + 31 foundation datums, 45 street profiles and two closed lakes'
scene['P07_origin_file']='campus_phase0661_pond_fixed.blend'
scene['P07_reference']='開發文檔/footprints_phase07.json'
checkpoint('campus_phase07_optimized',dict(adjusted=len(plan['shifts']),screening=len(v),reasons=plan['reason_counts']))
