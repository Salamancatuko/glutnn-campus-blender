"""Offline walking inspection atlas. Draw plan, labels and contact sheets from the delivered data."""
from paths8 import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from math import ceil
catalog=read(S/'catalog.json');labels=catalog['names']
@lru_cache(None)
def font(size,b=True):
    return ImageFont.truetype('C:/Windows/Fonts/'+('msjhbd.ttc' if b else 'msjh.ttc'),size)
def routeplan():
    site=read(Q/'site.json');route=read(D/'route_final.json')['paths']
    shapes=np.load(D/'survey.npz');a,b,u,v=-414.,-264.,599.,322.
    scale=3;w=int(scale*(u-a));h=int(scale*(v-b))
    page=Image.new('RGB',(w,h),'#f6f5ef');pen=ImageDraw.Draw(page)
    def xy(x,y):return round((x-a)*scale),round((v-y)*scale)
    def line(pts):return [xy(*p[:2])for p in pts]
    pen.polygon(line(site['edge']),'#e5ecdf')
    def paint(k,color):
        p=shapes[k];t=shapes[k+'__tri'];q=p[t].astype('d')
        n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);q=q[n[:,2]>.00001]
        for tri in q:pen.polygon(line(tri),color)
    for k in ['P07_Footways','P07_Entry_Terraces','P07_Connections','Env_Huizhi_Paths','Env_Feimeng_Walkway','Env_Huizhi_Garden']:paint(k,'#d8d6c5')
    for k in list(read(Q/'surface_lifts.json'))[:5]:paint(k,'#b5bdb6')
    for k in ['Env_Sports_Courts','Env_Track_And_Pitch']:paint(k,'#a5bfaf')
    for lake in site['lakes']:pen.polygon(line(lake),'#80bcc6')
    for k,pp in site['outlines'].items():
        for sh in pp:pen.polygon(line(sh),'#71848b')
    for row in route.values():pen.line(line(row['points']),'#fff7e8',10,joint='curve')
    for row in route.values():pen.line(line(row['points']),'#d9612e',6,joint='curve')
    for k,o in build.items():
        x,y=xy(o['x'],o['y'])
        if k=='D03':x,y=xy(-111,10.5)
        if k=='C10':x,y=xy(35,106)
        if k=='C09':x,y=xy(40,61)
        if k=='C11':x,y=xy(58,142)
        if k=='D02':x,y=xy(-177,-84)
        if k=='C05':x,y=xy(-326,-23)
        t=font(28)
        width=int(t.getlength(k)/2)+9
        pen.rounded_rectangle((x-width,y-20,x+width,y+20),7,'#304955')
        pen.text((x,y-1),k,fill='white',font=t,anchor='mm')
    for title,x,y in [('飛夢湖',338,-149),('北塘',181,46),('匯智廣場',249,-50),('田徑場',-112,-85),('籃球場',-229,53)]:
        pen.text(xy(x,y),title,fill='#254551',font=font(26),anchor='mm',stroke_fill='#eff4ef',stroke_width=3)
    pen.rounded_rectangle((45,46,940,209),18,'#183e42')
    pen.text((76,66),'階段 8    行人巡查範圍',font=font(44),fill='white')
    pen.line((77,160,153,160),'#ed8a56',9)
    pen.text((172,135),'84 條受測路線    /    31 個建築編號    /    北向朝上',font=font(31),fill='#e2eee6')
    x,y=xy(458,287)
    pen.line((x,y,x+300,y),'#314e52',5)
    for dx in [0,150,300]:pen.line((x+dx,y-12,x+dx,y+3),'#314e52',5)
    pen.text((x+150,y+23),'100 m',anchor='mm',font=font(26),fill='#314e52')
    page.resize((w*2//3,h*2//3),Image.Resampling.LANCZOS).save(D/'routes.png')
def board(file,title,subtitle,pairs,cols=2,width=608,height=380):
    g=18;pad=34;top=144
    n=ceil(len(pairs)/cols);w=width*cols+(cols-1)*g+2*pad
    m=Image.new('RGB',(w,top+n*(height+65)+15),'#f5f3ed')
    dp=ImageDraw.Draw(m)
    dp.rectangle((pad,31,pad+8,111),'#117265')
    dp.text((pad+30,19),title,font=font(42),fill='#143339')
    dp.text((pad+32,80),subtitle,font=font(23,False),fill='#435a5d')
    for i,(path,desc) in enumerate(pairs):
        x=pad+(i%cols)*(width+g);y=top+(i//cols)*(height+65)
        dp.rectangle((x,y,x+width-1,y+height-1),'#17292e')
        with Image.open(path)as im:
            im.thumbnail((width,height),Image.Resampling.LANCZOS)
            m.paste(im,(x+(width-im.width)//2,y+(height-im.height)//2))
        dp.text((x+3,y+height+11),desc,fill='#1b3f41',font=font(23))
    m.save(D/file,quality=93,subsampling=0)
def pairs():
    picked=['NorthEntry','LibEast','C09front','C01ramp','ArcN','D04west']
    items=[(D/tag/(k+'.png'),prefix+'   '+labels[k][1])for k in picked for tag,prefix in [('before','07'),('patrol','08')]]
    board('before_after.jpg','同站位比較    /    從行人視角檢查銜接','左側為階段 7，右側為階段 8。兩版各從當地完成面抬高 1.62 公尺。',items,2,672,420)
def show():
    keys=['東南向全景','西南向全景','南門','中軸與圖書館','運動場與北坡','飛夢湖與實訓樓','東南向暮色','南門暮色']
    board('showcase.jpg','階段 8    /    校園日景與暮色','沿用六部相機與兩組天空光。原尺寸 1920 × 1080。',[(D/'final'/('%02d.png'%i),'%02d   %s'%(i,s)) for i,s in enumerate(keys,1)],2,816,459)
def panos():
    items=[]
    for k,(name,desc) in catalog['panos'].items():
        p=D/'pano'/k/'pano_diff.png';d=read(p.with_suffix('.json'))
        items.append((p,name+'    '+d['source'].split('/')[0]))
    board('panorama_review.jpg','720yun    /    地面視角對照','每組左為實景，右為模型。依可辨識的構造選位，角度與距離為估計。',items,2,766,350)
if __name__=='__main__':
    for name in args() or ['routeplan','pairs','panos','show']:globals()[name]()