"""Package local offline evidence and validate the image manifests."""
from paths8 import *
from PIL import Image,ImageStat
from urllib.parse import unquote
from collections import Counter
import re
catalog=read(S/'catalog.json')
descriptions={
 'NorthEntry':'原本連續的前牆和欄杆封住紅色梯口。開口後增加兩級過渡，保留原有 26 級紅色踏步和中央扶手。',
 'LibEast':'上層入口與下層穿行各有自己的完成面。從東側可同時看到通道與架空平台。',
 'C01ramp':'食堂南門沿外牆安排兩段折返坡道，轉向平台淨深按 2.10 公尺建模。',
 'C09front':'依秀雅園南翼全景補齊入口闊階、兩側坡邊和綠帶。圖中級高與級數為模型配合值。',
 'C10walk':'將伸入步行路線的防護欄移回坡緣，保留通往中翼主門的橫向通道。',
 'C13walk':'靠柱側的平台局部加寬，通路從欄杆內側轉入主門。',
 'ArcN':'兩座門洞之間的淺色鋪面延至橋墩，原車道保留在下層。南北兩張以相同站位轉向觀察。',
 'ArcS':'由北橋站位轉向南側，檢查鋪地與斜接連廊的相對位置。',
 'GateCampus':'南門西側人行道與校內橫向步道連通。先前這段落在草地上。',
 'PondEast':'圖書館北面的水塘保留原有水面、側壁、底面及岸石。已檢查水體沒有開放邊。',
 'D04west':'外側入口在較低的道路與較高的門檻間補入階梯和平台，中央通道保持獨立。',
 'A05fore':'門廊前鋪地加寬，延伸至室外梯腳。保留既有藍色玻璃雨棚及雙層門扇。',
 'StadiumField':'從場內看西看台入口，新門前短階通過原欄杆所在的位置。',
 'Plaza':'調整南側斜面與圓形廣場的重疊範圍，縮小接縫高差，雕塑基座增加一圈低踏面。',
 'HallIn':'依現有柱距在實訓西區底層接通通道。此段根據動線推定，未取得可確定通道深度的全景。',
 'LibRun':'可由下層通道旁的樓梯走上東入口。拍攝高度以梯腳的完成面為準。'}
def generate():
    verified=read(D/'verification.json')
    sig=sha(dest);assert sig==verified['phase08']
    frame=read(D/'last_coverage.json')
    assert sig==frame['sha256']
    provenance={}
    def matches(img,source,h):
        if img in frame['outside']:
            assert h==frame['outside'][img] and source==frame['previous']
        else:assert source==sig,img
        provenance[img]=source
    result=dict(pair=[],walk=[],ref=[],show=[])
    hashes={};shots={}
    def inspect(p,wanted=None):
        assert p.exists(),p
        digest=sha(p)
        with Image.open(p) as im:
            if wanted:assert im.size==wanted,(p,im.size)
            im.thumbnail((128,128))
            assert ImageStat.Stat(im.convert('L')).stddev[0]>3.5,p
        path=p.relative_to(D).as_posix();hashes[path]=digest;return path
    def view(k,tag):
        p=D/tag/(k+'.png')
        r=read(p.with_suffix('.json'))
        if tag=='before':assert r['sha256']==SEED,k
        else:matches(tag+'/'+k+'.png',r['sha256'],r['png'])
        assert abs(r['cam'][2]-r['z']-1.62)<1.e-5
        rel=inspect(p,(880,550));assert hashes[rel]==r['png']
        return r,rel
    def where(cam,fov):
        return '位置  (%.1f, %.1f) m　·　視高 1.62 m　·　水平視角 %g°'%(cam[0],cam[1],fov)
    for k,(group,title) in catalog['names'].items():
        r,img=view(k,'patrol')
        item=dict(key=k,cam=r['cam'],title=title,group=group,image=img,note=descriptions.get(k,'地面站位按模型道路、平台、樓梯或坡面選取。'),where=where(r['cam'],r['hfov']))
        result['walk'].append(item);shots[k]=item
    order=['NorthEntry','LibEast','C09front','C01ramp','D04west','ArcN','A05fore','StadiumField','GateCampus','C10walk','C13walk','Plaza','HallIn']
    for k in dict.fromkeys(order+catalog['pairs']):
        b,old=view(k,'before');r=read(D/'patrol'/(k+'.json'))
        assert b['cam'][:2]==r['cam'][:2] and r['hfov']==b['hfov'] and np.allclose(np.subtract(r['aim'],r['cam']),np.subtract(b['aim'],b['cam'])),k
        note=descriptions.get(k,'拖動分隔線比對入口和鋪面，兩側沿用相同的光照與曝光。')
        if abs(b['z']-r['z'])>.03:note+='　此站的完成面標高調整了 %+.2f 公尺。'%(r['z']-b['z'])
        result['pair'].append({**shots[k],'old':old,'note':note})
    for k,(title,desc) in catalog['panos'].items():
        p=D/'pano'/k/'pano_diff.png';r=read(p.with_suffix('.json'))
        path=inspect(p);matches(path,r['sha256'],r['png'])
        assert hashes[path]==r['png'] and sha(Refs/r['source'])==r['reference_sha256']
        # The legacy comparison renderer stores coordinates to two decimal places.
        assert r['eye_height']==1.62 and r['cam_pos'][2]==round(r['ground']+r['eye_height'],2)
        group='環境參考' if k in ['Garden','Lake','Plaza','GatePlaza']else '建築與場地'
        result['ref'].append(dict(key=k,title=title,group=group,src=r['source'],image=path,
             old=(Path('../../../素材/references')/r['source']).as_posix(),cam=r['cam_pos'],note=desc,where=where(r['cam_pos'],r['fov_deg'])))
    log_show=(D/'show_final.txt').read_text(encoding='utf8',errors='replace')
    log_trim=(D/'show_trim.txt').read_text(encoding='utf8',errors='replace')
    for i,title in enumerate(['東南向全景','西南向全景','南門','中軸與圖書館','運動場與北坡','飛夢湖與實訓樓','東南向暮色','南門暮色'],1):
        key='%02d'%i;p=D/'final'/(key+'.png')
        assert 'complete '+key in log_show and 'GPU 64 1920' in log_show
        img=p.relative_to(D).as_posix()
        if i in frame['refresh']:
            assert 'complete '+key in log_trim
            provenance[img]=sig
        else:
            assert sha(p)==frame['prior_showcase'][img]
            provenance[img]=frame['previous']
        result['show'].append(dict(key=key,title=title,group='日景' if i<7 else '暮色',image=inspect(p,(1920,1080)),
          note='沿用原有展示機位，保留 HDRI、植栽、山林背景與材質設定。',where='Cycles  ·  1920 × 1080  ·  64 samples'))
    for file in ['routes.png','panorama_review.jpg','showcase.jpg','before_after.jpg']:inspect(D/file)
    (D/'thumbs').mkdir(exist_ok=True)
    previews={}
    for items in result.values():
        for row in items:
            img=row['image']
            if img not in previews:
                path=D/'thumbs'/(str(len(previews)+1).zfill(3)+'.jpg')
                with Image.open(D/img)as im:
                    im.thumbnail((200,132),Image.Resampling.LANCZOS)
                    im.convert('RGB').save(path,quality=85)
                previews[img]=path.relative_to(D).as_posix()
            row['thumb']=previews[img]
            for label in ['image','old']:
                if label in row:assert (D/row[label]).resolve().is_file()
    summary={k:len(q) for k,q in result.items()}
    assert summary==dict(pair=63,walk=131,ref=14,show=8),summary
    save(D/'render_manifest.json',dict(model=dest.name,sha256=sig,counts=summary,generated=stamp(),sha256_images=hashes,source_by_image=provenance))
    html=(S/'gallery.template.html').read_text(encoding='utf8').replace('__CONTENT__',json.dumps(result,ensure_ascii=False,separators=(',',':')))
    (D/'index.html').write_text(html,encoding='utf8')
    log('inspected',len(hashes),summary,sig)
if __name__=='__main__':generate()