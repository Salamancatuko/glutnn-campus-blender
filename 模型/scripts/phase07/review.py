"""Contact sheets for the local renders. No retouching or grading."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys,math
D=Path(__file__).resolve().parents[3]/'模型/renders/phase07'
def grid(items,filename,w=512,n=2):
    h=round(9*w/16)
    m=math.ceil(len(items)/n); r=max(21,round(w*.049))
    canvas=Image.new('RGB',(n*(w+5)+5,m*(h+r+5)+5),'#18242a')
    font=ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc',int(r*.58))
    for i,s in enumerate(items):
        name,title=s
        with Image.open(name) as im:
            im.thumbnail((w,h),Image.Resampling.LANCZOS)
            x=5+i%n*(w+5);y=5+i//n*(h+r+5)
            canvas.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
        ImageDraw.Draw(canvas).text((x+6,y+h+1),title,font=font,fill='#e9f2ef')
    canvas.save(filename,quality=94,subsampling=0)
if __name__=='__main__':
    key,w,n,*sel=sys.argv[1:]
    files=[D/key/(name+'.png') for name in sel] if sel else sorted((D/key).glob('*.png'))
    grid([(f,f.stem) for f in files],D/(key+'_review.jpg'),int(w),int(n))
