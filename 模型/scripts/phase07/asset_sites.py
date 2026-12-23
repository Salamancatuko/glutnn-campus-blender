"""Read-only sampling of planting sources and actual civil-stage projections."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
from buildings.refine_angles import get_mask
mask=get_mask()
log('env_props',len(mask.rect_zones),len(mask.arc_zones))
out={};inventory={}
for o in list(B.objects):
    if o.type!='MESH':continue
    k=o.name
    if k.startswith('GN_'):
        vv=coords(o)
        values=[vv]
        for name in ('P06Scale','P06Yaw','P06Slope'):
            a=np.empty(len(vv),dtype=np.float32)
            o.data.attributes[name].data.foreach_get('value',a)
            values.append(a)
        out[k]=np.column_stack(values)
    if k.startswith(('PH_Source_','Tree_','Lamp_','Palm_','Bench_','Shrub_','flag_','board_','car','shed_','bins_')):
        key=o.data.name
        if key in inventory:continue
        vv=coords(o)
        lo=vv.min(0);hi=vv.max(0);rad=np.linalg.norm(vv[:,:2],axis=1)
        base=vv[vv[:,2]<lo[2]+.19*(hi[2]-lo[2])]
        inventory[key]=dict(name=k,low=lo,high=hi,radius=float(rad.max()),minxy=base[:,:2].min(0),maxxy=base[:,:2].max(0),base=base[:,:2].mean(0))
    if k.startswith(('Env_Pad_Stairs','P07_Retaining','Env_Sports_Courts','Env_Track_And_Pitch','Env_Xiuya_Pond','Env_Feimeng_Lake','Env_Huizhi_Garden','SG_Center_Planter','Env_Feimeng_Pavilion','SG_Apron_Plaza')):
        out[k]=coords(o)
        o.data.calc_loop_triangles()
        a=np.empty(len(o.data.loop_triangles)*3,'i');o.data.loop_triangles.foreach_get('vertices',a)
        out[k+'__tri']=a.reshape(-1,3)
        out[k+'__M']=np.asarray(o.matrix_world)
    if k.startswith('PH_Source_'):log(k,o.data.name)
save(D/'template_data.json',inventory)
save(D/'mask.json',dict(rect=mask.rect_zones,arc=mask.arc_zones))
np.savez_compressed(D/'site_assets.npz',**out)
log('gate',get('SG_Center_Planter').matrix_world.translation[:])
log('done',len(out),len(inventory))
