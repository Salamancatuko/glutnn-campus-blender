"""Export height-only amendments separately. The committed phase 6 reference data are untouched."""
from civilplan import *
doc=read(R/'開發文檔/footprints.json')
doc['phase07']={'source':'campus_phase0661_pond_fixed.blend','vertical_reference':'south gate 0 m','grade_model':'模型/renders/phase07/terrain_delivery.npz','original':'開發文檔/footprints.json','accuracy':'local constrained estimate, not surveyed','base_delta_m':changes}
for b in doc['buildings']:
    k=b['id'].split('_')[0]
    if k in changes:b['base_z']=heights[k]
dump(D/'footprints_phase07.json',doc)
dump(D/'anchors.json',dict(changes=changes,heights=heights,courts=courts))
for g in [apron,*lakes]:
    assert g.is_valid
print(changes)
