"""Build traceable reference crops with uv run --with pillow python crop_pano_refs.py."""
from pathlib import Path
import json,re
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[3]
REF=ROOT/'素材/references'
OUT=ROOT/'模型/renders/ref_crops'
# measured on 209px square survey. 'context' indicates inferred / distant identification.
PLAN="""
gate/B01_west 18f 5 45 132 127
gate/B01_tower 18b 113 2 209 138
gate/B01_stone 18l 26 65 192 141
gate/B01_grid 18d 0 0 193 160
landmarks/B02a_north 20r 59 0 209 138
landmarks/B02a_side 20b 0 0 135 138
landmarks/B02a_B02b_roofs 30b 48 85 156 165
landmarks/B02b_court 24b 0 0 209 143
landmarks/B02b_bridge 24l 0 5 184 139
landmarks/B02b_facade 4052727b 0 97 96 204
landmarks/B03_B04_context 30f 0 95 125 141
landmarks/B03_tower 36b 25 8 183 137
landmarks/B04_wing_context 36r 93 15 209 127
teaching/A01_side 20b 127 68 209 114
teaching/A02_A03_context 10l 84 105 209 166
teaching/A04_side 4052712r 0 0 155 123
teaching/A05_entry 4052712f 2 0 209 145
teaching/A06_corridor 4052712b 43 0 209 136
teaching/A07_A08_front 30r 64 107 152 163
teaching/A_roofs 4052727l 0 113 209 209
teaching/A_canopy 4052712l 0 0 127 112
dorms/C09_entry 15r 57 10 209 163
dorms/C10_C11_side 15b 9 0 132 112
dorms/C15_context 10b 128 96 209 126
dorms/C03_C04_C04b_context 10r 86 101 209 150
dorms/C05_C07_context 10b 0 96 96 142
dorms/C12_C13_C14_context 10b 80 96 152 126
dorms/C01_roof 10b 0 133 111 209
dorms/C01_atrium 23f 0 0 209 151
dorms/C02_court 10r 7 122 117 207
sports/D01_gym 10b 127 112 209 153
sports/D02_stand 10d 106 58 209 209
sports/D03_curve 10b 135 140 209 189
sports/D04_context 10f 0 109 58 159
sports/Courts 27f 0 54 209 170
landscape/lake 30f 13 111 196 204
landscape/island 34r 0 56 209 153
landscape/pavilion 34l 0 32 89 115
landscape/axis 30r 0 110 104 209
landscape/plaza 30l 0 123 112 209
landscape/sculpture 31b 0 42 137 161
landscape/lamp 12b 78 44 150 127
landscape/palms 36f 0 0 208 151
"""
def build():
    index=(ROOT/'開發文檔/scene_index.md').read_text(encoding='utf-8')
    sources={}
    for folder in sorted(REF.glob('s_*')):
        assert folder.name in index
        for face in 'frbld':
            path=folder/f'pano_{face}.jpg'
            with Image.open(path) as im:
                sources[folder.name[2:]+face]=im.size
                im.verify()
    assert len(sources)==len(set(re.findall(r's_\d{7}',index)))*5
    records={}
    for row in PLAN.strip().splitlines():
        name,key,*coords=row.split()
        if len(key)==3: key='36237'+key
        src=REF/f's_{key[:-1]}/pano_{key[-1]}.jpg'
        dest=OUT/(name+'.jpg')
        dest.parent.mkdir(exist_ok=True,parents=True)
        with Image.open(src) as im:
            box=[round(int(x)*im.width/209) for x in coords]
            crop=im.crop(box)
            if crop.width<1200:
                crop=crop.resize((1200,round(1200*crop.height/crop.width)),Image.Resampling.LANCZOS)
            crop.save(dest,quality=96,subsampling=0)
            records[name]=dict(source=src.relative_to(REF).as_posix(),box=box,size=crop.size)
    (OUT/'manifest.json').write_text(json.dumps(dict(sources=sources,crops=records),indent=2),encoding='utf-8')
    print(len(sources),len(records))
if __name__=='__main__': build()
