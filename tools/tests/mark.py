import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required']); pg=b.new_page(viewport={'width':400,'height':860}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    pg.add_init_script("window.__marks=[]")
    pg.goto(APP); pg.wait_for_timeout(1000)
    pg.evaluate("void (() => { const oc=crash; window.crash=function(t){ __marks.push(['crash',t]); return oc(t); }; const ob=cowbell; window.cowbell=function(t){ __marks.push(['cowbell',t]); return ob(t); }; })()")
    for tab,btn,key in [('Simple','spPlay','simple'),('Groove','gPlay','groove')]:
        pg.click('#tab'+tab); pg.wait_for_timeout(300)
        pg.evaluate(f"Object.assign(trCfg('{key}'), {{on:true, mode:'steps', startBy:'pct', start:80, target:trBase('{key}')*1.3, reps:2, incBy:'pct', inc:5, bars:1, atEnd:'keep', mark:'crash'}}); save(); window.__marks=[];")
        print(tab, 'graph diamonds:', pg.evaluate("document.querySelectorAll('#trpGraph .trdia').length") if False else '')
        pg.click('#'+btn); pg.wait_for_timeout(300); print(' graph diamonds', pg.evaluate("document.querySelectorAll('#trpGraph .trdia').length"), 'dots', pg.evaluate("document.querySelectorAll('#trpGraph .trdot').length"))
        flashes=0
        for i in range(60):
            pg.wait_for_timeout(150)
            if pg.evaluate("document.getElementById('trpDia').classList.contains('on')"): flashes+=1
        r=pg.evaluate("[__marks.length, trRun.idx, trRun.rep]"); 
        steps=pg.evaluate("trRun.plan.steps.slice(0, trRun.idx+1).map(s=>s[1])")
        changes=sum(1 for i in range(1,len(steps)) if steps[i]!=steps[i-1])
        print(f' {tab}: crashes {r[0]} vs tempo changes so far {changes} (repeats {r[1]+1}); diamond seen in {flashes} of 60 checks')
        pg.click('#trpClose'); pg.evaluate(f"trCfg('{key}').on=false; save();")
    print(errs)
