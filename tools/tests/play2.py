import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required']); pg=b.new_page(viewport={'width':400,'height':860}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)[:200])); pg.on('dialog',lambda d:d.dismiss())
    pg.goto(APP); pg.wait_for_timeout(1200)
    pg.evaluate("""void (window._pk = async (ms, node) => { await ensureCtx(); const an = ctx.createAnalyser(); an.fftSize=2048; node.connect(an);
      const buf=new Float32Array(2048); let pk=0, ss=0, n=0; const t0=performance.now(); while(performance.now()-t0<ms){ await new Promise(r=>setTimeout(r,15)); an.getFloatTimeDomainData(buf); for(const v of buf){ pk=Math.max(pk,Math.abs(v)); ss+=v*v; n++; } } node.disconnect(an); return [+pk.toFixed(3), +Math.sqrt(ss/n).toFixed(3)]; })""")
    pg.click('#tabDrone'); pg.click('#drPlay'); pg.wait_for_timeout(600)
    print('drone [peak,rms]', pg.evaluate("_pk(1500, droneOut)"), 'on', pg.evaluate('droneOnFlag'))
    pg.evaluate("mixSetDrone(0)"); pg.wait_for_timeout(300); print('drone level 0', pg.evaluate("_pk(800, droneOut)"))
    pg.evaluate("mixSetDrone(0.6)"); pg.click('#drPlay'); pg.wait_for_timeout(2500); print('drone off', pg.evaluate("_pk(600, droneOut)"), 'on', pg.evaluate('droneOnFlag'))
    pg.click('#tabWorld')
    for m in ['carnatic','hindustani','brazil','flamenco','cuba','balkan','mideast']:
        pg.evaluate(f"(() => {{ const e=document.getElementById('w_{m}'); if (!e.checked) e.click(); }})()"); pg.wait_for_timeout(200)
        pg.click('#wPlay'); r=pg.evaluate("_pk(2500, master)"); pg.click('#wPlay'); pg.wait_for_timeout(300)
        print(f'world {m}: pre-limiter [peak, rms]', r)
    for tab,btn in [('Simple','spPlay'),('Play','play'),('Groove','gPlay'),('Machine','dmPlay'),('Rubato','rbPlay')]:
        pg.click('#tab'+tab); pg.click('#'+btn); r=pg.evaluate("_pk(2500, master)"); pg.click('#'+btn); pg.wait_for_timeout(300); print(f'{tab}: pre-limiter', r)
    print(errs)
