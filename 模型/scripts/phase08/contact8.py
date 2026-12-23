from paths8 import *
from PIL import Image,ImageDraw,ImageFont
def page(paths,name,cols=3,w=398,h=None):
    if h is None:h=round(w*.625)
    canvas=Image.new('RGB',(w*cols,(h+22)*((len(paths)+cols-1)//cols)),'#14232c')
    draw=ImageDraw.Draw(canvas)
    for i,p in enumerate(paths):
        with Image.open(p) as im:
            im.thumbnail((w,h),Image.Resampling.LANCZOS)
            x=i%cols*w;y=i//cols*(h+22)
            canvas.paste(im,(x,y+22))
        desc=p.stem
        if p.with_suffix('.json').exists():
            data=read(p.with_suffix('.json'));desc+='   '+data.get('stand','')+'  %.2f'%data.get('z',0)
        draw.text((x+6,y+3),desc,'white',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14))
    canvas.save(D/(name+'.jpg'),quality=92)
if __name__=='__main__':
    tag,*names=args()
    if names:page([D/tag/(k+'.png') for k in names],'contact')
    else:
        pp=sorted((D/tag).glob('*.png'),key=lambda p:p.stat().st_mtime)
        for i in range(0,len(pp),12):page(pp[i:i+12],f'{tag}_{i//12}',w=376)
        print(len(pp))