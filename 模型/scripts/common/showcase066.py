"""Assemble the P06.6 review sheets with the pinned renders. Run via uv run --with pillow."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageStat
import json
import hashlib
import sys

d = Path(__file__).resolve().parents[2] / 'renders/phase066'
titles = ['東南鳥瞰', '西南鳥瞰', '南門與空港大道', '慧智園與圖書館', '田徑場與北坡', '飛夢湖與實訓樓', '東南鳥瞰  /  暮色', '南門  /  暮色']
ink, gold, grey, bg = '#F7F9FF', '#F3BF77', '#B0C7D4', '#0E1C27'
def font(n):
    return ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', n)
def read(f):
    return json.loads(f.read_text(encoding='utf-8'))
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def gallery():
    shots = read(d/'shots.json')
    qa = read(d/'qa.json')
    sheet = Image.new('RGB', (2016, 2626), bg)
    pen = ImageDraw.Draw(sheet)
    pen.text((36, 30), '桂林理工大學   /   空港校區', font=font(47), fill=ink)
    pen.text((1980, 62), '全校建築總覽     /     PHASE 06.6', font=font(30), fill=gold, anchor='rm')
    pen.line((36, 114, 1979, 114), fill='#395464', width=2)
    meta = {}
    for i,title in enumerate(titles):
        p = d/'final'/f'{i+1:02}.png'
        entry = shots[p.name]
        assert entry['sha256'] == sha(p)
        assert bool(qa['frustum'][entry['camera']]) == (entry['action']=='cycles')
        with Image.open(p) as im:
            assert im.size == (1920,1080) and ImageStat.Stat(im.convert('L')).stddev[0]>6
            x,y = 36+i%2*984, 144+i//2*620
            sheet.paste(im.convert('RGB').resize((960,540), Image.Resampling.LANCZOS),(x,y))
            pen.text((x,y+555),f'{i+1:02d}',font=font(28),fill=gold)
            pen.text((x+64,y+552),title,font=font(30),fill=ink)
            meta[p.name] = dict(size=im.size,**entry)
    sheet.save(d/'showcase.jpg', quality=95, subsampling=0)
    (d/'renders_verified.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    print('Showcase verified',len(meta))

def panel(meta, right):
    w,h = meta['panel_resolution']
    with Image.open(d/meta['_pass']/meta['_key']/'pano_diff.png') as im:
        assert im.width == w*2+6, (im.size,w)
        x = im.width-w if right else 0
        return im.crop((x,im.height-h,x+w,im.height)).convert('RGB')

def review():
    keys = sorted(f.parent.name for f in (d/'after').glob('*/pano_diff.json'))
    assert len(keys)==13
    pairs = {}
    for key in keys:
        a,b = (read(d/f/key/'pano_diff.json') for f in ['before','after'])
        a.update(_pass='before',_key=key)
        b.update(_pass='after',_key=key)
        for attr in ['cam_pos','target_pos','fov_deg','source','box']:
            assert a[attr]==b[attr], (key,attr)
        for item in (a,b):
            assert ImageStat.Stat(panel(item,True).convert('L')).stddev[0]>3, key
        pairs[key]=(a,b)
    titles = {'B01':'B01   南門   /   角樓簷下通風帶',
        'B02a':'B02a   圖書館   /   東側拱橋、樓梯與女兒牆',
        'B02b':'B02b   行政樓   /   西橋接點與塔側平頂構件',
        'B04_N':'B04   實訓區北橋   /   對準道路的主拱與雙層廊道',
        'B04_S':'B04   實訓區南橋   /   斜向跨接兩翼',
        'C04b':'C04b   校醫室   /   端部疊瓦與凸窗',
        'C11':'C11   秀雅園北翼   /   前排遮擋，僅比對後排屋脊',
        'C14':'C14   9 棟女生公寓   /   球場方向受遮擋，屋面另見俯視圖',
        'C15':'C15   博雅樓   /   施工期遠景，中庭另見俯視圖',
        'D02':'D02   西看台   /   每翼 12 排連續踏面',
        'D03':'D03   北看台   /   第 7 條加寬，兩側各 6 條',
        'D03_side':'D03   北看台   /   教學區方向複核',
        'D04':'D04   建設指揮部   /   兩翼比例與屋面進深'}
    assert set(keys)==set(titles)
    axial={}
    for key in ['B04_N','B04_S']:
        a,b=(read(d/f/key/'pano_diff.json') for f in ['axial_before','axial_after'])
        a.update(_pass='axial_before',_key=key)
        b.update(_pass='axial_after',_key=key)
        for attr in ['cam_pos','target_pos','fov_deg','source','box']:
            assert a[attr]==b[attr],(key,attr)
        for item in (a,b):
            assert item['source']==pairs[key][0]['source'] and item['box']==pairs[key][0]['box']
            assert ImageStat.Stat(panel(item,True).convert('L')).stddev[0]>3
        axial[key]=(a,b)
    assert axial['B04_N'][1]['cam_pos']==axial['B04_S'][1]['cam_pos']
    draw_pairs(axial,[(k,titles[k]) for k in axial],'實訓區   /   同站位向北、向南覆核','bridges.jpg')
    print('Single-station pairs verified',len(axial))

    for fname,txt,sel in [('comparison_B','南門、圖書館與實訓區','B01 B02a B02b B04_N B04_S'),
            ('comparison_C','校醫室與宿舍區','C04b C11 C14 C15'),
            ('comparison_D','看台與建設指揮部','D02 D03 D03_side D04'),
            ('angles','空港校區   /   720yun 多角度覆核','B04_N B04_S C04b D03')]:
        draw_pairs(({**pairs,**axial} if fname=='angles' else pairs),[(k,titles[k]) for k in sel.split()],txt,fname+'.jpg')
    print('Pano pairs verified',len(pairs))

def draw_pairs(pairs,topics,heading,filename):
    w=546
    heights=[round(w*pairs[k][1]['panel_resolution'][1]/756) for k,_ in topics]
    sheet = Image.new('RGB',(1758,190+sum(heights)+96*len(topics)),bg)
    pen = ImageDraw.Draw(sheet)
    pen.text((36,22),heading,font=font(43),fill=ink)
    pen.text((1722,53),'PHASE 06.6',font=font(29),fill=gold,anchor='rm')
    pen.line((36,96,1721,96),fill='#395464',width=2)
    for j,txt in enumerate(['720yun 實景','階段 6.5','階段 6.6']):
        pen.text((36+j*(w+24),113),txt,font=font(28),fill=gold if j==2 else grey)
    y=155
    for (k,title),h in zip(topics,heights):
        a,b=pairs[k]
        pen.text((36,y+17),title,font=font(28),fill=ink)
        pen.text((1722,y+39),b['source'],font=font(22),fill=grey,anchor='rm')
        for j,im in enumerate([panel(b,False),panel(a,True),panel(b,True)]):
            sheet.paste(im.resize((w,h),Image.Resampling.LANCZOS),(36+j*(w+24),y+69))
        y+=h+96
    sheet.save(d/filename,quality=95,subsampling=0)

def plan():
    meta=read(d.parents[2]/'素材/references/sat_meta.json')
    ortho=Image.open(d.parents[2]/'素材/references/campus_sat_ortho.png')
    ext=read(d/'plan_extents.json')
    topics={'court':'實訓區   /   南北兩座跨路連廊','library':'圖書館與行政樓   /   東西橋接點',
            'dorm':'9 棟女生公寓與博雅樓   /   雙翼及中庭','clinic':'校醫室   /   端部屋面',
            'xiuya':'秀雅園北翼   /   角樓與屋面','command':'建設指揮部   /   西翼、中縫與東翼'}
    w=546
    sheet=Image.new('RGB',(1758,190+sum(round(w*ext[k][3]/ext[k][2])+96 for k in topics)),bg)
    pen=ImageDraw.Draw(sheet)
    pen.text((36,22),'空港校區   /   等比例俯視覆核',font=font(43),fill=ink)
    pen.text((1722,53),'PHASE 06.6',font=font(29),fill=gold,anchor='rm')
    pen.line((36,96,1721,96),fill='#395464',width=2)
    for j,txt in enumerate(['正射底圖  /  Esri','階段 6.5','階段 6.6']):
        pen.text((36+j*(w+24),113),txt,font=font(28),fill=gold if j==2 else grey)
    y=155
    for key,label in topics.items():
        cx,cy,W,H=ext[key]
        h=round(w*H/W)
        ref=ortho.crop(tuple(round(t) for t in ((cx-W/2-meta['x_min'])/meta['m_per_px_x'],
             (meta['y_max']-cy-H/2)/meta['m_per_px_y'],(cx+W/2-meta['x_min'])/meta['m_per_px_x'],
             (meta['y_max']-cy+H/2)/meta['m_per_px_y'])))
        pen.text((36,y+17),label,font=font(28),fill=ink)
        pen.text((1722,y+39),f'{W:g} × {H:g} m',font=font(23),fill=grey,anchor='rm')
        for j,im in enumerate([ref,Image.open(d/'plan_before'/(key+'.png')),Image.open(d/'plan_after'/(key+'.png'))]):
            assert ImageStat.Stat(im.convert('L')).stddev[0]>5
            sheet.paste(im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(36+j*(w+24),y+69))
        y+=h+96
    sheet.save(d/'plans.jpg',quality=95,subsampling=0)

if __name__=='__main__':
    plan()
    review()
    if '--review-only' not in sys.argv:
        gallery()
