"""Model-specific trace sheets built from the exact stored steering controls."""
from mechanics9 import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
DPI=2
@lru_cache(None)
def font(pt,b=True):
    return ImageFont.truetype('C:/Windows/Fonts/'+('msjhbd.ttc'if b else 'msjh.ttc'),pt*DPI)
def frames(which,r,lat):
    rec=read(OUT/'alignment.json')
    cand=[c for c in read(OUT/'sweep.json')['tests']if c['roads']==which]
    if which==[46,64]:cand=[c for c in cand if c['xy'][0]<-250]
    assert len(cand)==1
    c=cand[0];row=rec['junctions'][c['id']];rays=arms(row)
    for a,b in zip(rays,rays[1:]+rays[:1]):
        alpha=(b[0]-a[0])%(2*np.pi)
        if [a[2],b[2]]!=which or abs(np.degrees(alpha)-c['angle'])>.01:continue
        o=np.array(row['xy'])
        return trajectory(o,a[1],b[1],alpha,r,lat)
    raise ValueError(which)
def main():
    w=2400;h=1176;navy='#13383f';ink='#18343c';green='#087865';red='#ba3d27';gold='#e5993c'
    page=Image.new('RGB',(w*DPI,h*DPI),'#f5f6f0');d=ImageDraw.Draw(page)
    def label(x,y,t,n=25,col=ink,b=True,anchor='lm'):
        d.text((x*DPI,y*DPI),t,fill=col,font=font(n,b),anchor=anchor)
    def square(x,y,u,v,c,r=0):
        d.rounded_rectangle((x*DPI,y*DPI,u*DPI,v*DPI),radius=r*DPI,fill=c)
    square(0,0,w,160,navy)
    label(54,59,'小客車右轉檢查',51,'#fff')
    label(56,118,'以 4.36 × 1.82 公尺的車身沿後軸軌跡採樣。每個位置相隔至多 16 公分。',25,'#d1e5de',False)
    label(w-55,62,'61 個彎角  /  兩種轉向示例',32,'white',True,'rm')
    label(w-55,115,'北向朝上   •   三幅平面圖使用相同比例',24,'#bee2d3',False,'rm')
    plan=read_shapes('active');t=np.load(TEMP9/'pave9.npz')
    fillet=polygons_on_top('P09_Road_Returns',t)
    asphalt=merge([decks,fillet]);ped=merge([paving,plan['decks'],plan['walk']])
    notes=[
       ([46,64],4.65,1.20,'原路面','北側連續彎道','車身右側在轉向時超出原鋪裝邊緣。'),
       ([46,64],4.65,1.20,'調整後','北側連續彎道','保持相同轉向軌跡，圓角與漸寬處接住車身。'),
       ([48,45],4.25,.74,'調整後','食堂北側路口','縮小轉彎半徑並靠近中心，讓出原步道。')]
    for i,(pair,rad,offset,tag,title,desc) in enumerate(notes):
        p,v=frames(pair,rad,offset)
        swept=sh.union_all(v)
        bb=np.array(swept.bounds);centre=(bb[:2]+bb[2:])*.5
        dx=54+i*772;dy=260;side=748;ph=613
        label(dx,215,title,33)
        label(dx+side,215,tag,25,red if i==0 else green,True,'rm')
        scale=30.5
        def xy(a):
            x,y=np.asarray(a)-centre
            return (round((dx+side*.5+x*scale)*DPI),round((dy+ph*.5-y*scale)*DPI))
        L=box(centre[0]-side*.5/scale,centre[1]-ph*.5/scale,centre[0]+side*.5/scale,centre[1]+ph*.5/scale)
        def poly(g,col,stroke=None,sw=1):
            for m in parts(g.intersection(L),minarea=.0001):
                q=[xy(a)for a in m.exterior.coords]
                if col:d.polygon(q,col)
                if stroke:d.line(q,stroke,width=round(sw*DPI),joint='curve')
        def lin(p,c,n):
            d.line([xy(q) for q in p],c,width=round(n*DPI),joint='curve')
        square(dx,dy,dx+side,dy+ph,'#d5e4d2')
        poly(ped if i else paving,'#fffdf1','#b6c6be')
        poly(decks,'#667582')
        if i:poly(fillet,gold)
        # Show the fill translucent enough to see the original pavement seam.
        layer=Image.new('RGBA',page.size,(0,0,0,0));d2=ImageDraw.Draw(layer)
        for q in parts(swept):d2.polygon([xy(a)for a in q.exterior.coords],(82,233,195,122))
        page.paste(layer,(0,0),layer);del layer,d2
        poly(swept,None,'#c9fff2',2)
        for x in v[::6]:poly(x,None,'#cdf3ea',.94)
        out=swept.difference((decks if i==0 else asphalt).buffer(.008))
        poly(out,'#ef6744','#982f17',3.5)
        lin(p,ink,6);lin(p,'#fcfef9',2.75)
        for k in [len(p)//3,len(p)*3//4]:
            u=p[k+1]-p[k];u/=np.linalg.norm(u)
            d.polygon([xy(p[k]+u*a+left(u)*b)for a,b in [(.39,0),(-.3,.22),(-.3,-.22)]],ink)
        square(dx+15,dy+ph-62,dx+181,dy+ph-14,navy,5)
        label(dx+98,dy+ph-39,'未通過'if out.area>.0001 else '通過',23,'white',True,'mm')
        if i:assert out.area<.0001
        else:assert out.area>.01
        label(dx,920,'後軸半徑 %.2f m    /    側向偏移 %.2f m'%(rad,offset),25,navy)
        label(dx,975,desc,25,'#445c60',False)
    square(54,1022,w-54,1024,'#c2cec8')
    for x,c,name in [(54,'#667582','原路面'),(299,gold,'拓寬區'),(570,'#6ea9a1','車身掃過範圍'),(960,'#ef6744','越界區域'),(1280,navy,'後軸行進方向')]:
        square(x,1068,x+48,1096,c,3);label(x+66,1081,name,24)
    label(54,1136,'此處僅比對車身俯視外框與模型鋪裝範圍，未涵蓋會車、視距、所有車種及道路工程規範。',24,'#53686a',False)
    page.resize((w,h),Image.Resampling.LANCZOS).save(OUT/'turns.png')
if __name__=='__main__':main()