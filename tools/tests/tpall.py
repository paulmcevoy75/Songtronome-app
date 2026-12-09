import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
from playwright.sync_api import sync_playwright
T=[('Simple','spPlay','simple'),('Play','play','play'),('Rubato','rbPlay','rubato'),('Groove','gPlay','groove'),('World','wPlay','world'),('Machine','dmPlay','machine')]
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required']); pg=b.new_page(viewport={'width':400,'height':860}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)[:300])); pg.on('dialog',lambda d:d.dismiss())
    pg.goto(APP); pg.wait_for_timeout(1200)
    pg.evaluate("document.getElementById('w_brazil').click()")
    st = lambda: pg.evaluate("[document.getElementById('trpTitle').textContent, document.getElementById('trpBpm').textContent, document.getElementById('trpInfo').textContent, +trPos().toFixed(2), curPlayingTab()]")
    for tab,btn,key in T:
        pg.click('#tab'+tab); pg.wait_for_timeout(300)
        pg.evaluate(f"Object.assign(trCfg('{key}'), {{on:true, mode:'steps', startBy:'pct', start:80, target: trBase('{key}')*1.1, reps:1, incBy:'pct', inc:2.5, atEnd:'keep'}}); save(); trPaint();")
        pg.click('#'+btn); pg.wait_for_timeout(1200); a=st()
        pg.wait_for_timeout(int(min(9000, pg.evaluate(f"trRepSec('{key}')")*1000*1.3+500))); b2=st()
        pg.click('#trpRep'); pg.wait_for_timeout(300); h=st()
        pg.click('#trpPause'); pg.wait_for_timeout(300); pz=pg.evaluate("curPlayingTab()"); pg.click('#trpPause'); pg.wait_for_timeout(1200); rs=st()
        pg.click('#trpClose'); pg.wait_for_timeout(400)
        print(f"{tab}: open {a[0]!r} {a[1]} → after a repeat {b2[1]} ({b2[2]}) | hold {h[1]} | paused→{pz} resumed {rs[1]} playing={rs[4]} | after close {pg.evaluate('curPlayingTab()')}")
        pg.evaluate(f"trCfg('{key}').on=false; save(); trPaint();")
    print(errs)
