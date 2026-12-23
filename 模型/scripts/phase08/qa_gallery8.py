from pathlib import Path
import json
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parents[2]/'renders/phase08'
def run():
    errs=[];stats={}
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless=True,
          args=['--disable-background-networking','--no-first-run','--disable-sync'])
        page=browser.new_page(viewport=dict(width=1390,height=958))
        page.on('pageerror',lambda e:errs.append(str(e)))
        page.on('requestfailed',lambda req:errs.append(str(req.failure)+' '+req.url))
        page.goto((D/'index.html').as_uri())
        page.wait_for_function('document.querySelector("#old").naturalWidth > 0')
        def check():
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            assert page.locator('#after').evaluate('i=>i.complete&&i.naturalWidth>0')
        check()
        page.wait_for_function("Array.from(document.querySelectorAll('.row img')).slice(0,10).every(i=>i.naturalWidth>0)")
        page.screenshot(path=str(D/'gallery_desktop.jpg'),quality=89)
        page.locator('#plan img').click(position={'x':340,'y':264})
        assert '#walk/' in page.url
        for tab,count in [('pair',63),('walk',131),('ref',14),('show',8)]:
            page.locator('[data-m="'+tab+'"]').click()
            page.wait_for_function('document.querySelector("#after").complete')
            assert page.locator('.row').count()==count
            check()
            stats[tab]=count
            page.locator('#next').click()
            page.keyboard.press('ArrowLeft')
            if tab=='pair':
                page.locator('#last').click()
                assert page.locator('#handle').input_value()=='0'
                page.locator('#half').click()
                assert page.locator('#handle').input_value()=='50'
            if tab=='ref':
                page.fill('#search','3623724')
                assert page.locator('.row').count()==2
                page.locator('#next').click()
                page.wait_for_function('document.querySelector("#after").complete')
                check()
        page.set_viewport_size(dict(width=392,height=844))
        page.goto((D/'index.html').as_uri()+'#pair/NorthEntry')
        page.reload()
        page.wait_for_function('document.querySelector("#old").naturalWidth > 0')
        check()
        page.screenshot(path=str(D/'gallery_mobile.jpg'),quality=86)
        page.locator('#zone').select_option(label='北坡宿舍')
        assert page.locator('.row').count()>2
        assert '北坡宿舍' in page.locator('#category').inner_text()
        browser.close()
    critical=[e for e in errs if 'ERR_ABORTED' not in e]
    print(stats,'error',critical)
    assert not critical
    (D/'qa_gallery.json').write_text(json.dumps(dict(items=stats,checks=['desktop','phone','tabs','zone','search','slide','keys','links'],errors=critical),indent=2),encoding='utf8')
if __name__=='__main__':run()