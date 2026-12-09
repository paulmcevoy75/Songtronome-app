import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for L in ['en','de','ar','hi','ja']:
        ctx=b.new_context(viewport={'width':400,'height':860}); pg=ctx.new_page()
        cdp=ctx.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate',{'rate':6})
        pg.add_init_script(f"try{{localStorage.setItem('songtronome_lang','{L}')}}catch(e){{}}; window.__lt=[]; new PerformanceObserver(l=>l.getEntries().forEach(e=>__lt.push(e.duration))).observe({{type:'longtask',buffered:true}});")
        pg.goto(APP,wait_until='load')
        load=pg.evaluate("performance.now()")
        pg.wait_for_timeout(1500); pg.evaluate("__lt.length=0")
        r=[]
        for tab,btn in [('Machine','dmPlay'),('Play','play'),('Simple','spPlay')]:
            pg.click('#tab'+tab); pg.wait_for_timeout(300); pg.evaluate("__lt.length=0")
            pg.click('#'+btn); pg.wait_for_timeout(4000); pg.click('#'+btn)
            lt=pg.evaluate("__lt.slice()"); r.append(f"{tab}: {len(lt)} long, max {max(lt) if lt else 0:.0f}ms, sum {sum(lt):.0f}ms")
        print(L, f"load {load:.0f}ms |", ' | '.join(r)); ctx.close()
