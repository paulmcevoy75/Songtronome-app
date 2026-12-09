import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
# simulate minimizing: page hidden + timers throttled to once per 1.2 s; measure the gaps between scheduled beats
from playwright.sync_api import sync_playwright
T=[('Simple','spPlay'),('Play','play'),('Rubato','rbPlay'),('Groove','gPlay'),('World','wPlay'),('Machine','dmPlay')]
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required']); pg=b.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    pg.add_init_script("""
      window.__hidden=false; Object.defineProperty(document,'hidden',{get:()=>window.__hidden}); Object.defineProperty(document,'visibilityState',{get:()=>window.__hidden?'hidden':'visible'});
      const si=window.setInterval; window.setInterval=(f,ms,...a)=>{ let last=0; return si(()=>{ if(window.__hidden){ const n=performance.now(); if(n-last<1200) return; last=n; } f(...a); }, ms, ...a); };
      // record every sound start time
      window.__starts=[]; const st=AudioBufferSourceNode.prototype.start; AudioBufferSourceNode.prototype.start=function(t,...a){ __starts.push(t||0); return st.call(this,t,...a); };
      const os=OscillatorNode.prototype.start; OscillatorNode.prototype.start=function(t,...a){ __starts.push(t||0); return os.call(this,t,...a); };
    """)
    pg.goto(APP); pg.wait_for_timeout(1200)
    pg.evaluate("document.getElementById('w_brazil').click()")
    for tab,btn in T:
        pg.click('#tab'+tab); pg.wait_for_timeout(200); pg.click('#'+btn); pg.wait_for_timeout(1500)
        pg.evaluate("window.__starts=[]; window.__hidden=true; document.dispatchEvent(new Event('visibilitychange'))")
        t0=pg.evaluate("ctx.currentTime"); pg.wait_for_timeout(6000)
        r=pg.evaluate(f"""(() => {{ const t1=ctx.currentTime; const s=[...new Set(__starts.map(x=>+x.toFixed(4)))].filter(x=>x>={t0}&&x<=t1).sort((a,b)=>a-b); let gap=0; for(let i=1;i<s.length;i++) gap=Math.max(gap,s[i]-s[i-1]); return [s.length, +gap.toFixed(3), +(s[0]-{t0}).toFixed(3)]; }})()""")
        pg.evaluate("window.__hidden=false; document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(300); pg.click('#'+btn); pg.wait_for_timeout(300)
        print(f'{tab}: sounds in 6 s hidden: {r[0]}, biggest gap {r[1]} s, first after hide {r[2]} s')
    print(errs)
