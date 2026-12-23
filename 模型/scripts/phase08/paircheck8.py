from contact8 import *
def sheet(keys,tag,w=498,h=242):
    m=Image.new('RGB',(w*2,(h+21)*((len(keys)+1)//2)),'#152534');dp=ImageDraw.Draw(m)
    for j,k in enumerate(keys):
        x,y=w*(j%2),(h+21)*(j//2)
        meta=read(D/'pano'/k/'pano_diff.json')
        dp.text((x+6,y+1),k+'   '+meta['source']+'  /  '+meta['standing'],'white',font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',13))
        with Image.open(D/'pano'/k/'pano_diff.png') as im:
            im.thumbnail((w-2,h),Image.Resampling.LANCZOS)
            m.paste(im,(x+(w-im.width)//2,y+20))
    m.save(D/(tag+'.jpg'),quality=92)
if __name__=='__main__':sheet(args()[1:],args()[0])