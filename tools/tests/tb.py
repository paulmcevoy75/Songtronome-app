import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport={'width':400,'height':860}, has_touch=True, is_mobile=True); pg=c.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    pg.goto(APP); pg.wait_for_timeout(1200)
    cdp=c.new_cdp_session(pg)
    def touch(t, x, y): cdp.send('Input.dispatchTouchEvent', {'type': t, 'touchPoints': [] if t=='touchEnd' else [{'x': x, 'y': y}]})
    for tab, box, get in [('Simple','spBpmOut','sp().bpm'),('Rubato','rbBpmOut','RB().bpm'),('World','wBpmOut','wBpm()'),('Groove','gBpmOut','G().bpm'),('Machine','dmBpmOut','DM().bpm'),('Play','bpmOut','state.bpm')]:
        pg.click('#tab'+tab); pg.wait_for_timeout(250)
        if tab=='World': pg.evaluate("(() => { const e=document.getElementById('w_brazil'); if(!e.checked) e.click(); })()"); pg.wait_for_timeout(250)
        r=pg.evaluate(f"(() => {{ const r=document.getElementById('{box}').getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2]; }})()"); x,y=r
        # short tap, then type 9 5 with the cursor wherever the phone put it (move it to the end first, like Android does)
        touch('touchStart',x,y); pg.wait_for_timeout(80); touch('touchEnd',x,y); pg.wait_for_timeout(150)
        focused = pg.evaluate(f"document.activeElement.id==='{box}'")
        pg.evaluate(f"(() => {{ const e=document.getElementById('{box}'); e.setSelectionRange(e.value.length, e.value.length); }})()")
        pg.keyboard.type('95'); val=pg.input_value('#'+box); pg.keyboard.press('Enter'); pg.wait_for_timeout(100)
        t1=pg.evaluate(get)
        # hold: a plain slider, about 1 BPM per 2 px near the finger. Up 40 px = about +20 and it stays put while the finger rests; the top and bottom
        # of the bar = the tempos its labels show (the top 350 or more); back to the middle = where it started; the box beside it shows the tempo
        touch('touchStart',x,y); pg.wait_for_timeout(500); shown=pg.evaluate("!!document.querySelector('.tbs')"); kb=pg.evaluate(f"document.activeElement.id==='{box}'")
        touch('touchMove',x,y-40); pg.wait_for_timeout(300); s1=pg.evaluate(get); pg.wait_for_timeout(700); s2=pg.evaluate(get)
        touch('touchMove',x,y-900); pg.wait_for_timeout(300); top=pg.evaluate(get); lab=pg.evaluate("[...document.querySelectorAll('.tbs span')].map(e => +e.textContent)")
        touch('touchMove',x,y+900); pg.wait_for_timeout(300); low=pg.evaluate(get)
        touch('touchMove',x,y); pg.wait_for_timeout(300); mid=pg.evaluate(get); rd=pg.evaluate("document.querySelector('.tbs-read b').textContent")
        touch('touchEnd',x,y); pg.wait_for_timeout(200); gone=not pg.evaluate("!!document.querySelector('.tbs')"); boxv=pg.input_value('#'+box)
        ok = shown and not kb and t1==95 and 110 <= s1 == s2 <= 130 and top == lab[0] >= 350 and low == lab[1] < 95 and mid == 95 and rd == '95' and gone and boxv == '95'
        print(f"{tab}: tap focuses={focused} typed→'{val}' set={t1} | hold: slider={shown} keyboard={kb} up 40px→{s1} (rest {s2}) top→{top} bottom→{low} labels {lab} middle→{mid} readout={rd} closed={gone} box={boxv} {'PASS' if ok else 'FAIL'}")
    print(errs)
