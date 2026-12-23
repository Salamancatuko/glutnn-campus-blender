"""Layout original render files together for inspection, without colour or geometry changes."""
from release import *
from PIL import ImageDraw,ImageFont,ImageOps
def f(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('msjhbd.ttc' if bold else 'msjh.ttc'),size)
def layout(name,title,subtitle,tiles,items=2,ratio=16/9,tw=1174):
    margin=52;gap=20;ht=int(tw/ratio);row=ht+77
    lines=(len(tiles)+items-1)//items
    width=2*margin+items*tw+gap*(items-1)
    height=lines*row+225
    page=Image.new('RGB',(width,height),'#f7f6f0')
    pen=ImageDraw.Draw(page)
    pen.rectangle((margin,52,margin+11,139),'#006551')
    pen.text((margin+38,38),title,font=f(59,True),fill='#152f2b')
    pen.text((margin+41,117),subtitle,font=f(26),fill='#3f5d57')
    pen.text((width-margin,75),'PHASE    07',anchor='rm',font=f(36,True),fill='#006551')
    for j,(label,p) in enumerate(tiles):
        x=margin+j%items*(tw+gap);y=180+j//items*row
        with Image.open(p) as im:
            im=ImageOps.contain(im,(tw,ht),Image.Resampling.LANCZOS)
            if im.size!=(tw,ht):pen.rectangle((x,y,x+tw-1,y+ht-1),'#e1e5df')
            page.paste(im,(x+(tw-im.width)//2,y+(ht-im.height)//2))
        pen.text((x+1,y+ht+12),label,font=f(30,True),fill='#173c35')
    pen.line((margin,height-49,width-margin,height-49),fill='#9caba4',width=1)
    pen.text((margin,height-39),'桂林理工大學南寧分校    /    空港校區',font=f(20),fill='#42695b')
    pen.text((width-margin,height-38),sha(src)[:12],anchor='ra',font=f(19),fill='#42695b')
    page.save(D/(name+'.jpg'),quality=94,subsampling=0)
def panoramas():
    names=['C01','C05_C07','C15','D01','D02','D03','D04','C09','A01','B02a']
    paths=[D/'pano'/n/'pano_diff.png' for n in names]
    assert all(x.is_file() and read(x.with_suffix('.json'))['sha256']==sha(src) for x in paths)
    titles=['食堂','俊逸園與逸群園','博雅樓','體育館','西看台與主席台','弧形看台','南側指揮中心','秀雅園南翼','啟智樓','圖書館']
    layout('panorama_review','720yun 同鏡位覆核','每組左側為原圖裁片，右側為階段 7 模型。沿用階段 6.5 及 6.6 的視角。',[(n+'   '+t,p) for n,t,p in zip(names,titles,paths)],ratio=2.86,tw=1280)
def compiled():
    manifest=read(D/'render_manifest.json')
    a=sha(src);old=sha(M/'campus_phase0661_pond_fixed.blend')
    assert a==sha(master) and a==read(D/'collisions_delivery.json')['sha256']==read(D/'readback_master.json')['sha256']
    def frame(folder,stem):
        p=D/folder/(stem+'.png');q=manifest[folder+'/'+stem]
        assert q['sha256']==sha(p) and q['blend']==(old if folder=='compare_old' else a),stem
        with Image.open(p) as im:im.load();assert list(im.size)==q['resolution']
        return p
    labels=['東南鳥瞰','西南鳥瞰','南門與主軸','圖書館與慧智園','操場北望體育館','飛夢湖與實訓樓','東南鳥瞰 · 暮色','南門 · 暮色']
    images=[('%02d    %s'%(j+1,label),frame('final','%02d'%(j+1))) for j,label in enumerate(labels)]
    layout('showcase','空港校區  /  全校展示','沿用原有展示鏡位     ·     日間 6 張     /     暮色 2 張     ·     Cycles   1920 × 1080',images)
    tiles=[]
    for stem,name in [('steps','啟智樓與圖書館之間'),('courts','西側球場群'),('stadium','田徑場與北側看台'),('pond_detail','圖書館北側水塘')]:
        for folder,version in [('compare_old','6.6.1'),('compare_new','7')]:
            tiles.append((name+'    /    階段 '+version,frame(folder,stem)))
    layout('before_after','同鏡位前後對照','左側為 6.6.1 水塘修正版，右側為階段 7。每對使用相同鏡位、焦距與日光設定。',tiles,tw=1088)
    details=[(title,frame('detail',stem)) for stem,title in [('steps','四段踏階與落地平台'),('court_close','球架、場線與藍色看台'),('south_stands','指揮中心中央通道'),('pond_detail','圖書館北塘 · 日間'),('pond_detail_dusk','圖書館北塘 · 暮色')]]
    details.insert(3,('操場與體育館',frame('final','05')))
    layout('detail_review','場地細部','檢查入口與地面、看台與場坪、環池步道與石岸之間的銜接。',details)
    assert len(manifest)==21
    template=(S/'compare.html').read_text(encoding='utf-8')
    replace_text(D/'compare.html',template.replace('@DIGEST@',a[:12]))
    print('verified 21 render files',a)
if __name__=='__main__':
    if 'pano' in sys.argv:panoramas()
    if 'all' in sys.argv:compiled()
