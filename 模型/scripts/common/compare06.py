from PIL import Image,ImageDraw,ImageFont,ImageStat
from pathlib import Path
import sys
d=Path(__file__).resolve().parents[2]/'renders/phase06'
names=["final_showcase_v2_day/01_aerial_se_overview","final_showcase_v2_day/02_aerial_sw_overview","final_showcase_v2_day/03_hero_south_gate","final_showcase_v2_day/04_central_axis_library","final_showcase_v2_day/05_stadium_north_slope","final_showcase_v2_day/06_feimeng_lake_training","final_showcase_v2_dusk/01_aerial_se_overview","final_showcase_v2_dusk/03_hero_south_gate"]
folder=sys.argv[1]
for p in sorted((d/folder).glob('[0-9][0-9].png')):
    idx=int(p.stem)-1
    size=(960,540) if folder=='final' else (640,360)
    canvas=Image.new('RGB',(size[0]*2,size[1]+38),'#152535')
    for j,path in enumerate((d.parent/(names[idx]+'.png'),p)):
        im=Image.open(path)
        assert ImageStat.Stat(im.convert('L')).stddev[0]>6
        if folder=='final':assert im.size==(1920,1080)
        x=j*size[0]
        canvas.paste(im.convert('RGB').resize(size,Image.Resampling.LANCZOS),(x,38))
        ImageDraw.Draw(canvas).text((x+14,6),f'{idx+1:02}     /     PHASE 0{j+5}  '+('    '+folder if j else ''),font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',18),fill='#dce5ee')
    canvas.save(p.with_name(p.stem+'_compare.jpg'),quality=95)
