"""Lossless showcase files plus compact, offline before / after comparisons."""
from paths9 import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
cat=read(S9/'catalog9.json')
past=TEMP9/'test_past';present=TEMP9/'test_finalRoad';final=TEMP9/'test_show'
def jpg(im,p,q=95):
    p.parent.mkdir(exist_ok=True,parents=True)
    f=p.with_suffix('.tmp.jpg')
    im.convert('RGB').save(f,quality=q,subsampling=0,optimize=True)
    os.replace(f,p)
def prepare(part):
    shots=[];thumb=OUT/'thumbs';scores={}
    if part=='pairs':
        for row in cat['pairs']:
            key=row['key']
            for q,name in [(past,'before'),(present,'after')]:
                src=q/(key+'.png')
                with Image.open(src)as pic:
                    assert pic.size==(1440,810),src
                    im=pic.convert('RGB')
                    rgb=np.asarray(im.resize((360,203)),dtype=float)
                    assert np.std(rgb)>10 and 10<rgb.mean()<246
                    if q==past:
                        before=rgb
                    else:
                        scores[key]=float(abs(before-rgb).mean())
                        assert scores[key]>.06
                        jpg(im.resize((320,180),Image.Resampling.LANCZOS),thumb/(key+'.jpg'),84)
                    out=OUT/name/(key+'.jpg');jpg(im,out,95)
                    shots.append(dict(view=key,kind=name,width=im.width,height=im.height,source=sha(src),saved=sha(out)))
        save(OUT/'images_pairs.json',dict(shots=shots,pixel_difference=scores))
        log('pairs',len(scores),sorted(scores.items(),key=lambda h:h[1])[:3])
    if part=='shows':
        for row in cat['shows']:
            key=row['key'];src=final/(key+'.png');out=OUT/'final'/src.name
            out.parent.mkdir(exist_ok=True)
            with Image.open(src)as pic:
                assert pic.size==(1920,1080)
                assert np.std(np.asarray(pic.resize((480,270))))>8
                jpg(pic.resize((320,180),Image.Resampling.LANCZOS),thumb/(key+'.jpg'),86)
            shutil.copy2(src,out);assert sha(out)==sha(src)
            shots.append(dict(view=key,kind='show',source=sha(src),saved=sha(out)))
        save(OUT/'images_shows.json',shots)
    if part=='refs':
        for row in cat['refs']:
            key=row['key'];src=Refs/row['file'];out=OUT/'refs'/(key+'.jpg')
            with Image.open(src)as pic:
                im=pic.convert('RGB')
                assert im.width==im.height
                im.thumbnail((1280,1280),Image.Resampling.LANCZOS)
                jpg(im,out,94)
                sm=im.resize((224,224),Image.Resampling.LANCZOS)
                jpg(sm.crop((0,49,224,175)),thumb/(key+'.jpg'),84)
            shots.append(dict(pano=row['file'],source=sha(src),saved=sha(out)))
        save(OUT/'images_refs.json',shots)
@lru_cache(None)
def font(pt,b=True):return ImageFont.truetype('C:/Windows/Fonts/'+('msjhbd.ttc' if b else 'msjh.ttc'),pt)
def board(name):
    paired=name=='before_after'
    if paired:
        items={m['key']:m for m in cat['pairs']}
        keys=['eye_Gate','median','eye_S02','eye_H02','cafeTop','eye_C11side']
        rows=[(d+'/'+k+'.jpg',items[k]['title'])for k in keys for d in ['before','after']]
        title='校園道路與步道  /  同機位比較';info='左圖　階段 08　　右圖　階段 09';width=800
    else:
        rows=[('final/'+r['key']+'.png',r['title'])for r in cat['shows']]
        title='空港校區  /  日夜展示';info='原展示鏡頭　　日景 06   ＋   暮景 02';width=944
    h=width*9//16;g=20;pad=40;w=2*width+g+2*pad;top=157
    sheet=Image.new('RGB',(w,top+((len(rows)+1)//2)*(h+78)+18),'#f6f6f0')
    pen=ImageDraw.Draw(sheet);ink='#153a41'
    pen.rectangle((0,0,w,115),ink)
    pen.text((pad,56),title,font=font(43),fill='#fcfcf7',anchor='lm')
    pen.text((w-pad,56),info,font=font(27),fill='#bfe4dc',anchor='rm')
    for i,(rel,s) in enumerate(rows):
        x=pad+i%2*(width+g);y=top+i//2*(h+78)
        with Image.open(OUT/rel)as pic:sheet.paste(pic.resize((width,h),Image.Resampling.LANCZOS),(x,y))
        label=('原況'if i%2==0 else '調整後')if paired else ('0'+str(i+1))
        pen.text((x,y+h+30),label,font=font(26),fill='#04756c'if not paired or i%2 else '#6c7e85',anchor='lm')
        pen.text((x+(114 if paired else 61),y+h+30),s,font=font(26),fill=ink,anchor='lm')
    jpg(sheet,OUT/(name+'.jpg'),94)
if __name__=='__main__':
    for part in sys.argv[1:] or ['refs','pairs','shows']:
        prepare(part)
        if part=='pairs':board('before_after')
        if part=='shows':board('showcase')