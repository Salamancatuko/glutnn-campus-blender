"""Offline 720yun evidence checks. Run with uv run --with numpy --with pillow."""
import numpy as np
from pathlib import Path
import json
from PIL import Image

root=Path(__file__).resolve().parents[3]
refs=root/'素材/references'
out=root/'模型/renders/phase066'
def plane(id,face):
    return np.array(Image.open(refs/f's_{id}'/f'pano_{face}.jpg'))[:,:,2].astype(float)
def measure(v,spacing,offset):
    # Preserve wide multi-pixel peaks as one tread. Cross-check all samples visually.
    peaks=[]
    for i in range(2,len(v)-2):
        if v[i]<92 or v[i]<max(v[i-2:i+3]):continue
        if peaks and i-peaks[-1]<spacing:
            if v[peaks[-1]]<v[i]:peaks[-1]=i
        else:peaks.append(i)
    widths=[]
    for i in peaks:
        l=r=i
        while l>0 and v[l]>.80*v[i]:l-=1
        while r<len(v) and v[r]>.80*v[i]:r+=1
        widths.append(r-l-1)
    return dict(count=len(peaks),peaks=[t+offset for t in peaks],widths_px=widths,
                profile=[round(float(t),1) for t in v])

D=plane(3623710,'d')
B=plane(3623710,'b')
results={'D02':[],'D03':[]}
for x,y,start,stop in [(1596,1130,45,282),(1630,1070,44,280),(1294,1840,8,240)]:
    a=np.arange(start,stop)
    v=np.mean([D[(y+.444*a+i).astype(int),x+a] for i in range(-3,4)],axis=0)
    results['D02'].append(dict(origin=[x,y],slope=.444,range_px=[start,stop],**measure(v,11,start)))
for x,start,stop in [(1620,1700,1823),(1750,1712,1839),(2050,1754,1882)]:
    v=B[start:stop,x-5:x+5].mean(1)
    results['D03'].append(dict(x=x,range_px=[start,stop],**measure(v,6,start)))
for k,expected in [('D02',12),('D03',13)]:
    print(k,[q['count'] for q in results[k]])
    assert all(q['count']==expected for q in results[k])
# Hand-picked transitions on the native west/east roof edges. +/- two pixels per edge.
meta=json.loads((refs/'sat_meta.json').read_text(encoding='utf8'))
px=meta['m_per_px_x']
edges=[770,845,862,943]
results['D04']={'orthophoto_edges_x_px':edges,'y_px':1380,'widths_m':[round((b-a)*px,2) for a,b in zip(edges,edges[1:])],
                'model_intervals_m':[42,9,45],'note':'Intervals follow W-E. The middle strip may contain a low cover.'}
results['C15']={'orthophoto_link_centres_x_px':[806,875],'centres_x_m':[round(meta['x_min']+p*px,2) for p in (806,875)]}
results['sources']={'D02':'s_3623710/pano_d.jpg','D03':'s_3623710/pano_b.jpg','cross_check':'s_4052727/pano_f.jpg'}
(out/'measurements.json').write_text(json.dumps(results,indent=2),encoding='utf8')

# Source registration for subsequent runs. Rebuild just missing reference windows.
import hashlib
from PIL import ImageDraw, ImageFont
pins={}
(out/'ref').mkdir(exist_ok=True)
for key,(sid,face,x,y,w,h,*_) in json.loads((out/'views.json').read_text(encoding='utf-8')).items():
    source=refs/f's_{sid}/pano_{face}.jpg'
    ref=out/'ref'/f'{key}.png'
    with Image.open(source) as im:
        assert 0<=x<x+w<=im.width and 0<=y<y+h<=im.height
        window=im.crop((x,y,x+w,y+h)).convert('RGB')
    if not ref.exists():window.save(ref)
    with Image.open(ref) as im:
        assert im.size==(w,h) and im.convert('RGB').tobytes()==window.tobytes(),key
    pins[key]=dict(source=source.relative_to(refs).as_posix(),box=[x,y,x+w,y+h],
                   jpeg_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                   rgb_sha256=hashlib.sha256(window.tobytes()).hexdigest())
(out/'reference_checks.json').write_text(json.dumps(pins,indent=2),encoding='utf-8')
print('Exact source crops',len(pins))

def diagnostic():
    img=Image.new('RGB',(1696,1324),'#0e1c27')
    p=ImageDraw.Draw(img)
    gold,ink,muted,line='#f9c077','#f6f9fb','#b3c8d6','#395464'
    blue='#63c5fc'
    def label(x,y,s,n=25,c=ink,anchor='la'):
        p.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc',n),fill=c,anchor=anchor)
    label(42,24,'田徑場   /   看台排數判讀',44)
    label(1655,60,'720yun     s_3623710      /      原圖藍色通道',26,muted,'rm')
    p.line((42,98,1654,98),line,2)
    label(42,116,'曲線顯示沿取樣線的藍色通道值（0–255）。圓點標出局部峰值，數字按取樣方向排列。',26,muted)
    for sec,(k,title,src,caption) in enumerate([
            ('D02','西看台    /    每翼 12 條','pano_d.jpg','斜向取樣橫跨藍色踏面，兩翼共取三條線。保留主席台，兩翼採連續踏面。'),
            ('D03','北看台    /    6 條 ＋ 加寬帶 ＋ 6 條','pano_b.jpg','第 7 峰在三次取樣中寬 6、6、7 像素，多數相鄰峰約 3 像素。模型按通道處理，實際用途待確認。')]):
        base=181+sec*560
        label(42,base,k+'    '+title,33)
        label(1650,base+24,src,25,gold,'rm')
        for i,q in enumerate(results[k]):
            lo,hi=q['range_px']
            y=base+181+i*139
            x=lambda n:344+(n-lo)*1298/(hi-lo-1)
            Y=lambda v:y-105*v/255
            name=f"起點  {q['origin'][0]}, {q['origin'][1]}" if sec==0 else f"原圖  x = {q['x']}"
            label(42,y-99,name,24,ink)
            label(42,y-59,('偏移' if not sec else '縱向')+f'  {lo}–{hi-1} px',22,muted)
            for v in (0,128,255):
                p.line((344,Y(v),1642,Y(v)),line)
                if i==0:label(328,Y(v),str(v),17,muted,'rm')
            if sec:
                j=q['peaks'][6]
                p.rectangle((x(j-4),y-107,x(j+4),y),'#40362c')
            p.line([(x(j+lo),Y(v)) for j,v in enumerate(q['profile'])],blue,4)
            for m,j in enumerate(q['peaks']):
                a,b=x(j),Y(q['profile'][j-lo])
                highlight=sec and m==6
                c=gold if highlight else ink
                p.ellipse((a-5,b-5,a+5,b+5),c)
                label(a,b-10,str(m+1),21,c,'mb')
        label(42,base+487,caption,25,gold if sec else muted)
    img.save(out/'stand_profiles.png')
diagnostic()

