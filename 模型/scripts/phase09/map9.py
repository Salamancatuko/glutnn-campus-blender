"""North-up vector-derived campus access plan. Geometry is in the model frame."""
from design9 import *
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from functools import lru_cache
import contourpy
@lru_cache(None)
def font(size,b=True):
    return ImageFont.truetype('C:/Windows/Fonts/'+('msjhbd.ttc' if b else 'msjh.ttc'),size*AA)
AA=2;SCALE=3;w=3432;h=1905
x0=-460.;y1=353.
W,H=w*AA,h*AA
navy='#143943';fog='#f1f3ed';cream='#fffef8';stone='#626f7c';gold='#f3ab37';aqua='#008677';rust='#d95130'
def px(x,y):return (round((x-x0)*SCALE*AA),round((y1-y)*SCALE*AA))
def worldring(poly):return [px(*p[:2])for p in poly.coords]
def drawmap():
    desk=Image.new('RGB',(W,H),fog)
    d=ImageDraw.Draw(desk)
    def line(seq,colour,n=1.0):d.line(seq,fill=colour,width=max(1,round(n*AA)),joint='curve')
    def shape(g,colour,stroke=None,wide=1):
        for p in parts(g):
            pts=worldring(p.exterior)
            if p.interiors:
                a,b,r,t=p.bounds;x,y=px(a,t);u,v=px(r,b)
                mask=Image.new('1',(u-x+1,v-y+1))
                pen=ImageDraw.Draw(mask)
                pen.polygon([(i-x,j-y) for i,j in pts],1)
                for ring in p.interiors:pen.polygon([(i-x,j-y)for i,j in worldring(ring)],0)
                desk.paste(colour,(x,y,u+1,v+1),mask)
            else:d.polygon(pts,colour)
            if stroke:
                line(pts,stroke,wide)
                for ring in p.interiors:line(worldring(ring),stroke,wide)
    def point(pt,r,col,stroke,width=1.4):
        x,y=pt;r=round(AA*r)
        d.ellipse([x-r,y-r,x+r,y+r],col,stroke,width=round(AA*width))
    def label(x,y,s,size=21,col=navy,weight=True,anchor='mm',halo=cream,sw=3):
        d.text(px(x,y),s,fill=col,font=font(size,weight),anchor=anchor,stroke_width=AA*sw,stroke_fill=halo)
    campus0=Polygon(field['edge']).buffer(0);shape(campus0,'#deeadb','#a3bdae',2)
    for x in range(-400,670,100):
        for y in range(-200,350,100):
            a,b=px(x,y)
            line([(a-6*AA,b),(a+6*AA,b)],'#c3d1c7',1)
            line([(a,b-6*AA),(a,b+6*AA)],'#c3d1c7',1)
    # Sparse contours from the finished TIN, mostly to reveal the hill routes.
    from tin9 import height9
    xx=np.arange(-451.,601.,2.4);yy=np.arange(-266.,348.,2.4)
    a,b=np.meshgrid(xx,yy);pts=np.column_stack([a.ravel(),b.ravel()])
    z=height9(pts)
    shape_mask=~sh.contains_xy(campus0,*pts.T)
    z[shape_mask]=np.nan
    f=contourpy.contour_generator(x=xx,y=yy,z=z.reshape(a.shape))
    for lvl in np.arange(-6,57,2.5):
        for path0 in f.lines(lvl):
            if len(path0)>4:line([px(*p) for p in path0],'#c6d9c8',1.25)
    p=read(OUT/'landscape.json')['props']
    for k,old in props.items():
        if not k.startswith(('Tree_','Palm_','HillTree')):continue
        x,y,z=p.get(k,old)
        if -440<x<604 and -235<y<347 and campus0.contains(Point(x,y)):
            point(px(x,y),4.6 if k.startswith('Palm_')else 6.4,'#a1c9aa','#91b7a4',.8)
    for k,lake in enumerate(lakes):shape(lake,'#91d1da','#579aac',2)
    shape(stadium,'#b8d0bc','#fdfaf1',3)
    for c in panels.values():shape(c[0],'#b7cec6','#f8faf2',2)
    for i,row in enumerate(field['fields']):
        if row.get('tags',{}).get('sport')=='soccer':continue
        p1=Polygon(row['pts']).buffer(0)
        if p1.area>350 and p1.area<7000:shape(p1,'#b7cec6','#eef3e9',1.5)
    # Old paths, terraces and asphalt remain distinct from the phase 9 overlay.
    chart=read_shapes('active');s=read_shapes('marks');plan0=read_shapes('design')
    shape(shapes['Env_Huizhi_Garden'],'#cfccba','#efeee7',1.2)
    shape(merge([paving,bays,stairs,apron]),'#fff9e8','#b6bfb3',.75)
    shape(decks,'#a5adb4')
    shape(campus,stone)
    shape(s['P09_Light_Courts'],'#8998a2')
    shape(chart['walk'],'#88b8ae')
    shape(chart['decks'],aqua,'#f6fffa',.75)
    # Expand the painted widths only for legibility on paper.
    shape(chart['ext'].buffer(.20,quad_segs=2),'#eda754')
    for road in [40,41]:
        l=lanes[road]
        for dd in (35.,54.,137.,191.):
            v,u=tf(l,dd);u=u*(1 if road==40 else -1);n=left(u)
            d.polygon([px(*(v+t*u+b*n))for t,b in [(2.1,0),(-1.65,-1.45),(-.7,0),(-1.65,1.45)]],cream)
    for k,bodies in field['outlines'].items():
        if k.startswith('B01'):continue
        for body in bodies:
            p1=Polygon(body).buffer(0)
            shape(p1,'#acb7b5','#fffef8',1.65)
    for name in ['SG_West_Complex','SG_East_Complex','SG_Center_Planter']:
        shape(shapes[name],'#83949a','#fffef8',1.8)
    for k,r in read(OUT/'alignment.json')['cross'].items():
        t=np.radians(r['angle']);p1=np.array(r['xy']);a1=np.array([np.cos(t),np.sin(t)]);b1=left(a1)
        if r['style']=='zebra':
            for dd in np.linspace(-2.,2.,4):
                q=p1+b1*dd;line([px(*(q-1.66*a1)),px(*(q+1.66*a1))],cream,2.15)
        else:
            q=r['width']*.5
            line([px(*(p1-q*b1)),px(*(p1+q*b1))],'#e6a14d',8.2)
    for t in read(OUT/'pavements.json')['stair_data']:
        q=(np.array(t['p'])+np.array(t['q']))/2
        if t['key']=='Library':
            off=q+[10.,1.25];line([px(*q),px(*off)],cream,4.6)
            line([px(*q),px(*off)],rust,2.0);point(px(*q),3.7,rust,cream,1.0);q=off
        point(px(*q),13.7,rust,cream,2.5)
        x,y=px(*q);line([(x-7*AA,y+4*AA),(x-2*AA,y+4*AA),(x-2*AA,y),(x+3*AA,y),(x+3*AA,y-5*AA),(x+8*AA,y-5*AA)],cream,2.3)
    # Keep true-scale source crops at the native sampling density.
    crops=[]
    for xc,yc,title in [(248.,-137.,'主軸與飛夢湖  /  分隔帶階梯'),(151.,15.,'圖書館北側  /  上下層道路')]:
        x,y=px(xc,yc);crops.append([desk.crop((x-255,y-211,x+255,y+211)),title])
    # Labels refer to the model identifiers. D03 is the north stand here.
    moved={'D03':(-111,10.5),'D02':(-176,-80),'C11':(52,144),'C10':(41,106),'C09':(42,62),
           'C05':(-330,-22),'B01':(254,-231),'B03':(434,-108),'B04':(536,-107)}
    for k,row in build.items():
        x,y=px(*moved.get(k,(row['x'],row['y'])))
        size=21;tt=font(size);dx=int(tt.getlength(k)/2)+8*AA
        d.rounded_rectangle((x-dx,y-16*AA,x+dx,y+16*AA),6*AA,navy)
        d.text((x,y-AA),k,cream,font=tt,anchor='mm')
    for x,y,name in [(339,-146,'飛夢湖'),(182,47,'北塘'),(250,-58,'匯智廣場'),(-111,-74,'田徑場'),(-231,55,'籃球場'),
                       (64,289,'北側球場'),(240,-248,'南門'),(-260,211,'生活區'),(190,11,'圖書館'),(483,-61,'實訓區')]:
        label(x,y,name,24,navy,True,sw=3)
    # Orientation and scale are kept clear of the model.
    label(636,301,'N',29)
    x,y=px(636,276)
    d.polygon([(x,y-46*AA),(x-19*AA,y+21*AA),(x,y+12*AA),(x+19*AA,y+21*AA)],navy)
    a,b=px(459,323)
    line([(a,b),(a+300*AA,b)],navy,4)
    for dx in (0,150,300):line([(a+dx*AA,b-10*AA),(a+dx*AA,b+2*AA)],navy,3)
    for r,lbl in [(0,'0'),(150,'50'),(300,'100 m')]:
        d.text((a+r*AA,b+22*AA),lbl,navy,font=font(21),anchor='mm')
    page=desk.resize((w,h),Image.Resampling.LANCZOS)
    page.save(OUT/'plan.png')
    titlefont=ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc',25)
    pp=ImageDraw.Draw(page)
    for j,(pic,title) in enumerate(crops):
        x=2086+j*566;y=272
        pp.rounded_rectangle((x-12,y-69,x+522,y+434),10,cream,'#c8d6d0',2)
        pp.text((x+10,y-37),title,navy,titlefont,anchor='lm')
        pp.text((x+500,y-37),'2×','#257665',titlefont,anchor='rm')
        page.paste(pic,(x,y))
    return page
def deliver():
    img=drawmap()
    # Portable map without furniture for interactive zoom and location pins.
    page=Image.new('RGB',(w,h+276),cream);page.paste(img,(0,140))
    p=ImageDraw.Draw(page)
    def type1(x,y,t,n=30,colour=navy,b=True,a='lm'):
        p.text((x,y),t,colour,font=ImageFont.truetype('C:/Windows/Fonts/'+('msjhbd.ttc' if b else 'msjh.ttc'),n),anchor=a)
    p.rectangle((0,0,w,139),navy)
    type1(56,69,'空港校區    /    道路與步行系統',54,cream)
    type1(w-55,69,'階段 09     •     校內道路  7.22 km      /      39 處橫越點      /      5 組階梯',30,'#d3ede6',True,'rm')
    p.line((0,h+140,w,h+140),fill='#bbc9c7',width=2)
    for i,(label,col)in enumerate([('原有車道',stone),('淺色共用路面','#8998a2'),('新增步道',aqua),('主軸人行帶','#88b8ae'),('轉角與嵌鋪','#e6a14d'),('階梯',rust),('既有鋪面','#fff0d1')]):
        x=[56,361,715,1014,1341,1682,1910][i]
        p.rounded_rectangle((x,h+188,x+50,h+222),5,fill=col)
        type1(x+68,h+204,label,29)
    type1(w-52,h+204,'本圖依模型繪製，符號放大以利閱讀。',27,'#506a70',False,'rm')
    page.save(OUT/'network.png')
    save(OUT/'plan_frame.json',dict(width=w,height=h,x0=x0,y1=y1,scale=SCALE))
    log('map',page.size)
if __name__=='__main__':deliver()