import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
from playwright.sync_api import sync_playwright
SH=[('ar','Simple',0),('ar','Play',0),('ar','TRAINER',0),('ar','SETTINGS',0),('de','Machine',0),('ru','Play',0),('hi','World',0),('ja','Simple',0),('zh','Groove',0),('ko','Drone',0)]
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for i,(L,t,_) in enumerate(SH):
        pg=b.new_page(viewport={'width':400,'height':800},device_scale_factor=2); pg.on('dialog',lambda d:d.dismiss())
        pg.add_init_script(f"try{{localStorage.setItem('songtronome_lang','{L}')}}catch(e){{}}")
        pg.goto(APP); pg.wait_for_timeout(1300)
        if t=='SETTINGS': pg.evaluate("document.getElementById('openSettings').click()"); pg.wait_for_timeout(300); pg.evaluate("document.getElementById('langSel').scrollIntoView({block:'center'})")
        elif t=='TRAINER':
            pg.click('#tabSimple'); pg.evaluate("Object.assign(trCfg('simple'),{on:true,mode:'steps',startBy:'pct',start:80,target:120,reps:1,incBy:'pct',inc:5,atEnd:'keep',mark:'crash'}); save(); trPaint();")
            pg.click('#spPlay'); pg.wait_for_timeout(2500)
        else:
            pg.click('#tab'+t); pg.wait_for_timeout(300)
            if t=='World': pg.evaluate("document.getElementById('w_hindustani').click()"); pg.wait_for_timeout(400)
        pg.wait_for_timeout(300); pg.screenshot(path=f'{TMP}/ls_{i:02d}_{L}_{t}.png'); pg.close()
