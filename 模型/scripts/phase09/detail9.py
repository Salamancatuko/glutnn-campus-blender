"""Two registered Cycles views and a close-up of the C14 apron repair."""
from proof9 import *
def run():
    info=read(OUT/'c14_verification.json')
    assert info['max_seam_m']<.0012
    sheet=Image.new('RGB',(2016,1374),'#f4f6f1')
    d=ImageDraw.Draw(sheet)
    teal='#143841';ink='#17373d';text='#455e61'
    d.rectangle((0,0,sheet.width,91),fill=teal)
    d.text((33,21),'C14   /   九棟宿舍西側梯腳',fill='white',font=font(36))
    d.text((1980,45),'階段 09　·　局部修整前後',fill='#c9e6de',font=font(26),anchor='rm')
    for j,(name,cap) in enumerate([('test_cornerBefore','修整前'),('test_cornerAfter','修整後')]):
        xx=32+992*j
        for h,k in [(160,'entry'),(721,'corner')]:
            src=TEMP9/name/('c14_'+k+'.png')
            with Image.open(src)as pic:
                assert pic.size==(960,540)
                sheet.paste(pic.convert('RGB'),(xx,h))
        d.text((xx,106),cap,fill=teal,font=font(30))
        y=1285
        d.text((xx,y),['西側步道在扶手旁高出平台約 84 mm。','平台旁的直邊已接齊，最大高差約 1.14 mm。'][j],font=font(26),fill=ink)
        d.text((xx,y+42),['局部土面比平台高約 4 mm。','平台表面與下方土面至少相隔 58.6 mm。'][j],font=font(21,False),fill=text)
    jpg(sheet,OUT/'c14_detail.jpg',95)
if __name__=='__main__':run()
