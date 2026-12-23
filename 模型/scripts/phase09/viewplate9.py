"""Compare Blender material-mode output at the same projection before
and after substituting the two reduced tree assets. No edits to pixels."""
from proof9 import *
def make():
    pub=read(OUT/'published.json')
    state=read(OUT/'live_state.json')
    assert pub['sha256']==read(OUT/'preview_render_test.json')['sha256']
    assert state['preview']==sha(S9/'switch9.py') and state['views']==['MATERIAL']
    old=TEMP9/'revisions/08_before_preview'
    inputs=[(old/'viewport_active.png',TEMP9/'vp_new9.png'),(old/'zoom_check9.png',TEMP9/'zoom_final9.png')]
    sheet=Image.new('RGB',(2240,1510),'#f4f6f1');d=ImageDraw.Draw(sheet)
    ink='#17373d'
    d.rectangle((0,0,2240,97),fill='#143841')
    d.text((32,21),'圖書館北塘   /   材質預覽的樹形',fill='white',font=font(38))
    d.text((2208,47),'同一視角　·　下排放大 4 倍',fill='#c9e6de',font=font(27),anchor='rm')
    for j,title in enumerate(['原簡化預覽','更新後的道路巡查預覽']):
        xx=32+j*1104
        d.text((xx,116),title,font=font(33),fill=ink)
        for i,y in enumerate([184,804]):
            with Image.open(inputs[i][j])as im:
                assert im.width==(1072 if i==0 else 1000)
                sheet.paste(im.convert('RGB'),(xx+(1072-im.width)//2,y))
        d.text((xx,1386),['樹冠的散片投影在路面上，遠看像草簇。','樹幹、枝條與葉片連起來，可辨認前景樹列。'][j],font=font(26),fill=ink)
        d.text((xx,1439),['原樹形保留，可從 Blender 文字編輯器切回。','正式算圖沿用完整樹木，北塘水面及光照維持原樣。'][j],font=font(22,False),fill='#455e61')
    jpg(sheet,OUT/'viewport_comparison.jpg',95)
if __name__=='__main__':make()
