from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageStat
import json,hashlib
d=Path(__file__).resolve().parents[2]/'renders/phase06'
paths=[d/'final'/f'{j:02}.png' for j in range(1,9)]
titles=['東南鳥瞰','西南鳥瞰','南門與空港大道','慧智園與圖書館','田徑場與北坡','飛夢湖與實訓樓','東南鳥瞰  /  暮色','南門  /  暮色']
sheet=Image.new('RGB',(1660,2224),'#111e29')
pen=ImageDraw.Draw(sheet)
font=lambda n:ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc',n)
pen.text((22,16),'桂林理工大學   /   空港校區',font=font(39),fill='#f4f7f5')
pen.text((1638,44),'ARCHVIZ     /     PHASE 06',font=font(26),fill='#becdd8',anchor='rm')
meta={}
for i,p in enumerate(paths):
 with Image.open(p) as im:
  assert im.size==(1920,1080) and p.stat().st_mtime>(d.parent.parent/'campus_phase06_photoreal.blend').stat().st_mtime
  assert ImageStat.Stat(im.convert('L')).stddev[0]>6
  x,y=22+i%2*816,96+i//2*530
  sheet.paste(im.convert('RGB').resize((800,450),Image.Resampling.LANCZOS),(x,y))
  pen.text((x,y+464),f'{i+1:02d}',font=font(25),fill='#e8b673')
  pen.text((x+58,y+461),titles[i],font=font(28),fill='white')
  meta[p.name]=dict(size=im.size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
sheet.save(d/'showcase.jpg',quality=95,subsampling=0)
(d/'renders_verified.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
print('verified',len(meta))
