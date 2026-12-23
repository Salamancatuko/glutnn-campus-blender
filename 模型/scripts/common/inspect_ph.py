import bpy
from pathlib import Path
a=Path(__file__).resolve().parents[3]/'素材/assets/polyhaven'
for p in a.glob('*/*.blend'):
    with bpy.data.libraries.load(str(p),link=False) as (src,dest):dest.objects=src.objects
    print('LIB',p.stem,[(o.name,len(o.data.polygons),[round(t,2) for t in o.dimensions],[m.name for m in o.data.materials if m],len(o.modifiers)) for o in dest.objects if o and o.type=='MESH'][:10])
    print('PATH',[(i.name,i.filepath[-63:]) for i in bpy.data.images if p.stem in i.filepath][:5])