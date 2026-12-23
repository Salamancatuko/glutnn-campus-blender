"""Working registration diagrams drawn from evaluated ground projections."""
from network9 import *
from PIL import Image,ImageDraw,ImageFont
views=dict(axis=(218,-242,286,-85,7),lake=(185,-123,313,47,5),south=(-50,-224,250,-79,4),
    west=(-305,-164,-220,25,5),north=(-215,-15,-18,109,6),dorm=(-304,76,-35,213,4),high=(-24,-12,187,79,6),
    east=(391,-228,602,-19,4),highroad=(-88,75,123,325,3),camp=(-434,-258,664,315,1.6),
    track=(-236,-223,-20,-94,4),wd=(-371,-40,-210,127,5),gate=(210,-249,295,-189,10))
def plot(key,extras=(),dots=True,base=True,labels=True):
    a,b,u,v,s=views[key]
    frame=box(a,b,u,v);w=round((u-a)*s);h=round((v-b)*s)
    doc=Image.new('RGB',(w,h),'#dae8d5');p=ImageDraw.Draw(doc)
    def xy(x,y):return (int(round((x-a)*s)),int(round((v-y)*s)))
    def seq(g):return [xy(*pt[:2]) for pt in g.coords]
    def poly(g,fill):
        for part in parts(g.intersection(frame)):
            p.polygon(seq(part.exterior),fill=fill)
            for hole in part.interiors:p.polygon(seq(hole),fill='#dae8d5')
    if base:
        for g,c in [(facade,'#c2967c'),(merge([stadium,*[k[0]for k in panels.values()]]),'#a1c4bb'),(merge(lakes),'#6395a3'),(decks,'#656d80'),(bays,'#848e92'),(apron,'#bbb1a0'),(sidewalk,'#b0bacb'),(paving,'#fff6e5'),(stairs,'#e58e61'),(shapes['P07_Retaining_Stone'],'#86805a'),(shapes['Env_Huizhi_Garden'],'#c2bc97'),(shapes['SG_Center_Planter'],'#465c38'),(shapes['SG_West_Complex'],'#c2967c'),(shapes['SG_Gate_West'],'#412221'),(shapes['SG_Gate_East'],'#412221'),(shapes['SG_East_Complex'],'#c2967c'),(yellow,'#e1ad37'),(crossing,'#fff'),(shapes['P07_D04_Crossing'],'#fff')]:
            poly(g,c)
        for k,r in walks.items():
            p.line([xy(*pt)for pt in r['points']],fill='#a6514b',width=1)
    for g,c in extras:poly(g,c)
    if dots:
        for k,(x,y,z) in props.items():
            if not(a<x<u and b<y<v):continue
            if k.startswith(('HillTree','Tree','Palm','Shrub')):c='#306839';r=max(1,s*.45)
            elif k.startswith('Lamp'):c='#21212b';r=max(1,s*.29)
            else:
                poly(propfoot(k),'#753164');continue
            x,y=xy(x,y)
            p.ellipse((x-r,y-r,x+r,y+r),c)
    if labels:
        step=10 if s>=4 else 20 if s>=2.5 else 50
        f=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',11)
        for x in np.arange(np.ceil(a/step)*step,u,step):
            for y in np.arange(np.ceil(b/step)*step,v,step):
                i,j=xy(x,y);p.ellipse([i-1,j-1,i+1,j+1],'#565254')
                if j>h-step*s*1.1 or j<step*s:p.text((i,j+1),str(int(x)),fill='#272121',font=f,stroke_fill='#eee9df',stroke_width=1)
                if i<step*s or i>w-step*s*1.1:p.text((i,j-12),str(int(y)),fill='#272121',font=f,stroke_fill='#eee9df',stroke_width=1)
    doc.save(TEMP9/('grid_'+key+'.png'))
if __name__=='__main__':
    for key in sys.argv[1:] or list(views):plot(key)