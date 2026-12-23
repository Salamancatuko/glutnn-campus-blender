from site_data import *
from PIL import Image,ImageDraw,ImageFont
def sheet(groups,fn,w=340,h=190):
    n=max(len(f) for _,f,*etc in groups)
    a=Image.new('RGB',(n*w,len(groups)*(h+20)),'#13212e')
    g=ImageDraw.Draw(a)
    for r,(name,faces,*rest) in enumerate(groups):
        f=rest[0] if rest else .49
        if not isinstance(f,list):f=[f]*len(faces)
        for i,face in enumerate(faces):
            with Image.open(R/f'素材/references/s_{name}/pano_{face}.jpg') as im:
                y=max(0,min(im.size[1]-int(im.size[0]*h/w),int(im.size[1]*(f[i]-.5*h/w))))
                crop=im.crop((0,y,im.width,y+int(im.size[0]*h/w)))
                a.paste(crop.resize((w,h),Image.Resampling.LANCZOS),(i*w,r*(h+20)))
            g.text((i*w+5,r*(h+20)+h+1),f'{name}/{face}',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14),fill='#EFF7FF')
    a.save(D/(fn+'.jpg'),quality=94)
if __name__=='__main__':
    sheet([(3623710,'fbrld',.73),(3623730,'fbrld',.69),(4052727,'fbrld',.72)],'skyref',348,226)
    sheet([(3623727,'fbrl'),(3623715,'fbrl'),(3623720,'fbrl'),(4052712,'fbrl'),(3623731,'fbrl'),(3623734,'fbrl'),(3623736,'fbrl')],'roadref',340,169)
