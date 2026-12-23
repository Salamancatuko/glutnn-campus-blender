"""Check offline navigation, image decoding, slider, zoom, keyboard, and phone layout."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,tempfile
D=Path(__file__).resolve().parents[2]/'renders/phase09'
T=Path(tempfile.gettempdir())/'campus09_3b69257e'
U=(D/'index.html').as_uri()
def run():
    msgs=[];failed=[]
    def valid(p):
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    with sync_playwright()as api:
        b=api.chromium.launch(executable_path='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless=True,args=['--disable-background-networking','--no-first-run','--disable-sync'])
        p=b.new_page(viewport={'width':1440,'height':937});p.set_default_timeout(5500)
        p.on('pageerror',lambda e:msgs.append(str(e)))
        p.on('requestfailed',lambda r:failed.append([r.url,r.failure]))
        p.goto(U)
        p.wait_for_function("document.querySelector('#after').naturalWidth===1440&&document.querySelector('#old').naturalWidth===1440")
        valid(p);p.screenshot(path=str(T/'desktop.jpg'),quality=94)
        assert p.locator('.row').count()==33
        for n in [0,43,100,43]:
            p.locator('[data-val="'+str(n)+'"]').click()
            assert p.locator('#scrub').input_value()==str(n)
        v=p.locator('#view').bounding_box()
        p.mouse.move(v['x']+v['width']*.43,v['y']+120)
        p.mouse.down();p.mouse.move(v['x']+v['width']*.7,v['y']+140,steps=8);p.mouse.up()
        assert 67<int(p.locator('#scrub').input_value())<73
        p.locator('#next').click()
        p.wait_for_url('**/index.html#pair/eye_M01')
        p.keyboard.press('ArrowLeft');p.wait_for_url('**/index.html#pair/gateIn')
        p.wait_for_function("document.querySelector('.row[aria-current]').dataset.key==='gateIn'")
        p.keyboard.press('ArrowRight');p.keyboard.press('ArrowRight');p.keyboard.press('ArrowLeft')
        p.wait_for_function("location.hash==='#pair/eye_M01'&&document.querySelector('.row[aria-current]').dataset.key==='eye_M01'")
        p.locator('#filter').select_option(label='教學與圖書館')
        p.wait_for_url('**/index.html#pair/teachTop')
        assert p.locator('.row').count()==8
        p.locator('#pinThis').click()
        p.wait_for_url('**/index.html#map/teachTop')
        p.locator('#zoomIn').click();p.locator('#zoomOut').click()
        p.locator('#resetPlan').click();valid(p)
        p.screenshot(path=str(T/'mapdesk.jpg'),quality=92)
        p.locator('.pin.focus').click()
        p.wait_for_url('**/index.html#pair/teachTop')
        for mode,n in [('show',8),('ref',8),('pair',33),('map',33)]:
            p.locator('[data-tab="'+mode+'"]').click()
            p.wait_for_function("s=>document.querySelector('[data-tab='+s+']').hasAttribute('aria-current')",arg=mode)
            p.wait_for_function("Array.from(document.querySelectorAll('.row img')).every(i=>i.complete && i.naturalWidth>0)")
            assert p.locator('.row').count()==n
            valid(p)
            if mode!='map':
                for idx in range(n):
                    target=p.locator('.row').nth(idx)
                    kk=target.get_attribute('data-key');target.click()
                    p.wait_for_function("k=>document.getElementById('after').src.includes('/'+k+'.') && document.getElementById('after').naturalWidth>0",arg=kk)
                    if mode=='pair':
                        p.wait_for_function("k=>document.getElementById('old').src.includes('/'+k+'.') && document.getElementById('old').naturalWidth===1440",arg=kk)
        p.locator('[data-tab="checks"]').click();p.locator('#checks').wait_for()
        p.wait_for_function("Array.from(document.querySelectorAll('#checks img')).length===3 && Array.from(document.querySelectorAll('#checks img')).every(i=>i.complete&&i.naturalWidth>0)")
        valid(p)
        p.locator('.evidence').screenshot(path=str(T/'offline_evidence.jpg'),quality=93)
        p.goto(U+'#pair/eye_S02')
        p.locator('#pondLinks').wait_for()
        assert p.locator('#pondLinks a').count()==2
        p.goto(U+'#pair/gateIn')
        p.locator('#pondLinks').wait_for(state='hidden')
        for width in [390,320,740,920,1130,1580]:
            p.set_viewport_size({'width':width,'height':880})
            for mode in ['pair','show','ref','map','checks']:
                p.locator('[data-tab="'+mode+'"]').click()
                p.wait_for_function("k=>document.querySelector('[data-tab='+k+']').hasAttribute('aria-current')",arg=mode)
                valid(p)
                if width==390 and mode in ['pair','map']:
                    p.evaluate('window.scrollTo(0,0)')
                    p.wait_for_function("k=>document.getElementById(k).naturalWidth>0",arg=('after' if mode=='pair' else 'basemap'))
                    p.screenshot(path=str(T/('mobile_'+mode+'.jpg')),quality=89)
        b.close()
    assert not msgs and not failed,(msgs,failed)
    report=dict(browser='Edge / file URL',pairs=33,showcase=8,reference=8,widths=[320,390,740,920,1130,1440,1580],
      slider=True,map=True,hash_routes=True,keyboard=True,pond_and_viewer=True,errors=msgs,loads_failed=failed)
    (D/'gallery_qa.json').write_text(json.dumps(report,indent=2),'utf8')
    print(report)
if __name__=='__main__':run()