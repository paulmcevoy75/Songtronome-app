import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required']); c=b.new_context(viewport={'width':400,'height':860}, has_touch=True); pg=c.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)[:300]))
    pg.goto(APP); pg.wait_for_timeout(1200); pg.click('#tabSimple')
    pg.evaluate("Object.assign(trCfg('simple'), {on:true, mode:'steps', startBy:'pct', start:70, target:241.5, reps:1, incBy:'pct', inc:3, bars:1, atEnd:'keep'}); save(); trPaint();")
    pg.click('#spPlay'); pg.wait_for_timeout(600)
    st = lambda: pg.evaluate("[document.getElementById('trpBpm').textContent, document.getElementById('trpInfo').textContent, document.getElementById('trpState').textContent, +trPos().toFixed(2)]")
    print('screen open:', pg.evaluate("tpOpen()"), st())
    pg.wait_for_timeout(3500); print('after 3.5 s:', st())
    pg.click('#trpRep'); a=st(); pg.wait_for_timeout(3500); b2=st(); print('hold on:', a, '→ after 3.5 s', b2)
    pg.click('#trpRep'); pg.wait_for_timeout(3000); print('hold off, 3 s:', st())
    pg.click('#trpPause'); pg.wait_for_timeout(300); a=st(); print('paused:', a, 'playing', pg.evaluate('spPlaying')); pg.wait_for_timeout(1500)
    pg.click('#trpPause'); pg.wait_for_timeout(500); print('pause again → resumes:', st(), 'playing', pg.evaluate('spPlaying'))
    pg.click('#trpPlay'); pg.wait_for_timeout(500); print('play → from the beginning:', st())
    pg.screenshot(path=TMP+'/trp.png')
    # slide on the graph to 70% across and let go
    box=pg.locator('#trpGraph svg').bounding_box(); x0=box['x']+box['width']*0.2; x1=box['x']+box['width']*0.7; y=box['y']+box['height']/2
    pg.mouse.move(x0,y); pg.mouse.down(); pg.mouse.move(x1,y,steps=8); mid=st(); pg.mouse.up(); pg.wait_for_timeout(600); print('while sliding:', mid, '→ after letting go:', st(), 'playing', pg.evaluate('spPlaying'))
    # frog mode, hold, pause
    pg.evaluate("Object.assign(trCfg('simple'), {mode:'frog', frogBy:'min', frogMin:1}); save();"); pg.evaluate("tpReplan()"); pg.wait_for_timeout(1500)
    print('frog:', st()); pg.click('#trpRep'); a=st(); pg.wait_for_timeout(1500); print('frog hold:', a, '→', st()); pg.click('#trpRep'); pg.wait_for_timeout(1000); print('frog released:', st())
    print('tempo box shows', pg.evaluate("document.getElementById('spBpmOut').value"))
    pg.click('#trpClose'); pg.wait_for_timeout(300); print('closed; playing', pg.evaluate('spPlaying'), 'screen', pg.evaluate('tpOpen()'))
    print(errs)
