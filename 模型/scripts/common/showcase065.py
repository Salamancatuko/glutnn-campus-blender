"""Assemble the P06.5 review sheets with the pinned renders. Run via uv run --with pillow."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageStat
import json
import hashlib
import sys

d = Path(__file__).resolve().parents[2] / 'renders/phase065'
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
    pen.text((1980, 62), '全校建築總覽     /     PHASE 06.5', font=font(30), fill=gold, anchor='rm')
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
    topics = [('B03_tower','B03   實訓西區   /   八角塔樓與底層拱廊'),
              ('B04','B04   實訓東區   /   雙層連廊與中央拱門'),
              ('C09','C09   秀雅園南翼   /   退縮門廳與山牆窗'),
              ('D04','D04   校區建設指揮部   /   分離式藍色雙坡屋頂')]
    keys = sorted(f.parent.name for f in (d/'after').glob('*/pano_diff.json'))
    assert len(keys)==25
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
    draw_pairs(pairs,topics,'空港校區   /   720yun 結構勘誤','errata_comparison.jpg')
    group_titles = dict(A='教學區',B='南門、圖書館與實訓區',C='生活與宿舍區',D='體育及校區建設區')
    captions = {
        'A01':'A01   啟智樓   /   端牆與外廊',
        'A02_A03':'A02、A03   崇明樓與物華樓   /   屋面',
        'A04':'A04   探源樓   /   右側外梯與雨棚',
        'A05':'A05   蘊德樓   /   左側外梯與雨棚',
        'A06':'A06   玉成樓   /   開敞平台與外梯',
        'A07_A08':'A07、A08   上善樓與致行樓   /   教學樓群',
        'A_roofs':'A02 至 A08   群樓屋脊與通風窗',
        'B01':'B01   南門   /   保留結構，調整花槽內植栽',
        'B02a':'B02a   圖書館   /   保留北立面與屋頂',
        'B02b':'B02b   行政樓   /   保留原有屋面與連接段',
        'B03':'B03、B04   實訓樓群   /   前庭、廊道及兩翼',
        'C01':'C01   食堂   /   縱向高窗帶',
        'C02':'C02   智慧商學院   /   東翼開口與分段屋頂',
        'C03_C04_C04b':'C03、C04、C04b   青工樓雙坡屋頂   /   校醫室保留',
        'C05_C07':'C05、C07   俊逸園與逸群園   /   宿舍屋脊與山牆',
        'C10_C11':'C10、C11   秀雅園   /   中翼山牆，北翼與角樓保留',
        'C12_C13_C14':'C12、C13、C14   軒宇樓與玉臨樓長翼   /   9 棟女生公寓保留',
        'C15':'C15   博雅樓   /   體育館後方遮擋，保留原狀',
        'D01':'D01   體育館   /   抬高拱頂與高窗帶',
        'D02':'D02   體育場西看台   /   直線座席與主席台',
        'D03':'D03   體育場北看台   /   弧形座席'
    }
    captions.update(dict(topics))
    assert set(captions)==set(keys)
    for letter,name in group_titles.items():
        group = [(k,captions[k]) for k in keys if k.startswith(letter)]
        draw_pairs(pairs,group,letter+'   /   '+name,'comparison_'+letter+'.jpg')
    print('Pano pairs verified',len(pairs))

def draw_pairs(pairs,topics,heading,filename):
    w=546
    heights=[round(w*pairs[k][1]['panel_resolution'][1]/770) for k,_ in topics]
    sheet = Image.new('RGB',(1758,190+sum(heights)+96*len(topics)),bg)
    pen = ImageDraw.Draw(sheet)
    pen.text((36,22),heading,font=font(43),fill=ink)
    pen.text((1722,53),'PHASE 06.5',font=font(29),fill=gold,anchor='rm')
    pen.line((36,96,1721,96),fill='#395464',width=2)
    for j,txt in enumerate(['720yun 實景','階段六原模型','階段 6.5 修正後']):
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

if __name__=='__main__':
    review()
    if '--review-only' not in sys.argv:
        gallery()
