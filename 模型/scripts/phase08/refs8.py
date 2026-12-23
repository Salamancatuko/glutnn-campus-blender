from paths8 import *
from PIL import Image,ImageDraw,ImageFont
outdoor=['3623712','3623715','3623718','3623720','3623724','3623727','3623731','3623734','3623736','4052712']
elevated=['3623710','3623730','4052727']
def sheet(keys,tag,size=233):
    m=Image.new('RGB',(size*5,(size+23)*len(keys)),'#101721')
    pen=ImageDraw.Draw(m)
    for j,key in enumerate(keys):
        for k,face in enumerate('frbld'):
            with Image.open(Refs/f's_{key}/pano_{face}.jpg') as im:
                im.draft('RGB',(size,size));im.thumbnail((size,size))
                x,y=k*size,j*(size+23)
                pen.text((x+8,y+3),key+'     '+face,fill='white',font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',15))
                m.paste(im,(x,y+22))
    m.save(D/f'{tag}.jpg',quality=94)
if __name__=='__main__':
    sheet(outdoor[:5],'field1');sheet(outdoor[5:],'field2')
    others=[p.name[2:] for p in Refs.glob('s_*') if p.name[2:] not in outdoor+elevated]
    sheet(others,'interiors',82)
    rec={}
    for p in sorted(Refs.glob('s_*/pano_*.jpg')):
        with Image.open(p) as im:rec[p.relative_to(Refs).as_posix()]=dict(size=im.size,sha256=sha(p))
    save(D/'originals.json',rec);log(len(rec))
