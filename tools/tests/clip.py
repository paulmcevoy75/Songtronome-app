import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
import sys, json
from playwright.sync_api import sync_playwright
LS=sys.argv[1].split(',')
TABS=['Simple','Play','Rubato','Groove','World','Drone','Tuner','Machine']
JS="""(pane)=>{const P=document.querySelector(pane); if(!P) return [];
 return [...P.querySelectorAll('button,label,span,summary,option,h2,h3,div,a,small,b')].filter(e=>e.offsetParent && e.clientWidth>0 && e.scrollWidth>e.clientWidth+2 && getComputedStyle(e).overflowX!=='auto' && getComputedStyle(e).overflowX!=='scroll' && e.textContent.trim() && !e.closest('[translate=no],.notr,svg,canvas'))
  .map(e=>(e.id?'#'+e.id:e.tagName+'.'+(e.className||'').toString().split(' ')[0])+' '+(e.scrollWidth-e.clientWidth)+'px: '+e.textContent.trim().replace(/\\s+/g,' ').slice(0,50))}"""
res={}
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for L in LS:
        pg=b.new_page(viewport={'width':400,'height':860}); pg.on('dialog',lambda d:d.dismiss())
        pg.add_init_script(f"try{{localStorage.setItem('songtronome_lang','{L}')}}catch(e){{}}")
        pg.goto(APP); pg.wait_for_timeout(1200)
        out=set()
        def chk(pane,lbl):
            pg.evaluate(f"document.querySelectorAll('{pane} details').forEach(d=>d.open=true)"); pg.wait_for_timeout(250)
            for x in pg.evaluate(JS,pane): out.add(lbl+' | '+x)
        for t in TABS:
            pg.click('#tab'+t); pg.wait_for_timeout(300)
            if t=='World':
                for m in ['carnatic','hindustani','brazil','flamenco','cuba','balkan','mideast']:
                    pg.evaluate(f"document.getElementById('w_{m}').click()"); pg.wait_for_timeout(300); chk('#paneWorld','World/'+m)
            else: chk('#pane'+t, t)
        chk('header','header'); chk('nav','nav')
        pg.evaluate("document.getElementById('openSettings').click()"); pg.wait_for_timeout(300); chk('#paneSettings','Settings')
        res[L]=sorted(out); pg.close()
json.dump(res,open(TMP+'/clip.json','w'),ensure_ascii=False,indent=1)
for L in LS: print(L,len(res[L]))
