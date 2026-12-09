import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
import sys, json, time
from playwright.sync_api import sync_playwright
W = int(sys.argv[1]) if len(sys.argv)>1 else 400
TABS = ['Simple','Play','Rubato','Groove','World','Drone','Tuner','Machine']
out = []
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream'])
    pg=b.new_page(viewport={'width':W,'height':860})
    pg.add_init_script('''
      window.__T = new Set();
      const norm = t => t.replace(/\\s+/g,' ').trim();
      const add = t => { t = norm(t||''); if (t.length > 1 && /[A-Za-z]{2}/.test(t)) __T.add(t); };
      const scan = root => { if (!root) return; if (root.nodeType === 3){ if (!root.parentElement || !root.parentElement.closest('script,style')) add(root.data); return; }
        if (root.nodeType !== 1) return; if (root.matches('script,style')) return;
        for (const a of ['aria-label','title','placeholder','alt']) if (root.hasAttribute(a)) add(root.getAttribute(a));
        for (const c of root.childNodes) scan(c); };
      new MutationObserver(ms => { for (const m of ms){ if (m.type==='characterData') scan(m.target); else if (m.type==='attributes') scan(m.target); else m.addedNodes.forEach(scan); } })
        .observe(document, {subtree:true, childList:true, characterData:true, attributes:true, attributeFilter:['aria-label','title','placeholder','alt']});
      addEventListener('DOMContentLoaded', () => scan(document.body));
    ''')
    errs=[]; ctxlabel=['load']
    pg.on('pageerror',lambda e:errs.append((ctxlabel[0],'PAGEERR',str(e)[:300])))
    pg.on('console',lambda m: errs.append((ctxlabel[0],'CONSOLE',m.text[:300])) if m.type=='error' else None)
    pg.on('dialog',lambda d:d.dismiss())
    pg.goto(APP); pg.wait_for_timeout(1500)
    def overflow(lbl):
        o = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
        if o > 2: out.append(f'OVERFLOW {lbl}: page {o}px wider than screen')
    def sweep(pane, lbl, maxn=260, tab=None):
        Q = f"""(() => {{ const P = document.querySelector('{pane}'); window._els = [...P.querySelectorAll('button, select, input, summary')].filter(e => e.offsetParent && !e.disabled && e.type!=='file' && e.id!=='langSel'); return _els.length; }})()"""
        def ensure():
            pg.keyboard.press('Escape')
            pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close()); document.querySelectorAll('.sheet:not([hidden])').forEach(s=>{const c=s.querySelector('.close,[data-close],.shx'); if(c) c.click(); else s.hidden=true;})")
            if tab=='SETTINGS' and pg.evaluate("document.getElementById('paneSettings').hidden"): pg.evaluate("document.getElementById('openSettings').click()")
            elif tab and tab!='SETTINGS' and pg.evaluate(f"document.querySelector('{pane}').closest('.pane').hidden"):
                pg.evaluate(f"document.getElementById('tab{tab}').click()")
            pg.evaluate(f"document.querySelectorAll('{pane} details').forEach(d=>d.open=true)")
            return pg.evaluate(Q)
        n = pg.evaluate(f"""(() => {{ const P = document.querySelector('{pane}'); window._els = [...P.querySelectorAll('button, select, input, summary')].filter(e => e.offsetParent && !e.disabled && e.type!=='file' && e.id!=='langSel'); return _els.length; }})()""")
        done=0
        i=-1
        while True:
            i+=1
            n = ensure()
            if i >= min(n,maxn): break
            info = pg.evaluate(f"""(() => {{ const e = _els[{i}]; if (!e || !e.isConnected || !e.offsetParent) return null;
               return [e.tagName, e.type||'', e.id||'', (e.textContent||e.getAttribute('aria-label')||'').trim().slice(0,30), e.tagName==='SELECT'? e.options.length:0]; }})()""")
            if not info: continue
            tag,typ,id_,txt,nopt = info
            ctxlabel[0] = f'{lbl} {tag}#{id_} "{txt}"'

            try:
                if tag=='SELECT':
                    for k in range(min(nopt,12)):
                        pg.evaluate(f"(() => {{ const e=_els[{i}]; if(!e.isConnected) return; e.selectedIndex={k}; e.dispatchEvent(new Event('input',{{bubbles:true}})); e.dispatchEvent(new Event('change',{{bubbles:true}})); }})()")
                        pg.wait_for_timeout(40)
                elif tag=='INPUT' and typ in ('range','number','text'):
                    pg.evaluate(f"(() => {{ const e=_els[{i}]; const v = e.type==='range' ? (+e.min + (+e.max - +e.min)*0.3) : (e.type==='number' ? (e.min||'3') : e.value); e.value=v; e.dispatchEvent(new Event('input',{{bubbles:true}})); e.dispatchEvent(new Event('change',{{bubbles:true}})); }})()")
                else:
                    if any(w in txt.lower() for w in ['delete','remove','import','export','download','share','loop','song','tune file']) and tag=='BUTTON' and 'loop'!=txt.lower(): 
                        pass
                    pg.evaluate(f"(() => {{ const e=_els[{i}]; if(e.isConnected) e.click(); }})()")
                    pg.wait_for_timeout(60)
                    if pg.evaluate("!!document.querySelector('.sheetbg')"):
                        k = pg.evaluate("(window._sh=[...document.querySelectorAll('.sheetbg select, .sheetbg input, .sheetbg button')].filter(e=>e.offsetParent)).length")
                        for j in range(min(k,30)):
                            ctxlabel[0] = f'{lbl} sheet from "{txt}" item {j}'
                            pg.evaluate(f"(() => {{ const e=_sh[{j}]; if(!e||!e.isConnected) return; if(e.tagName==='SELECT'){{ e.selectedIndex=Math.min(1,e.options.length-1); e.dispatchEvent(new Event('change',{{bubbles:true}})); }} else if(e.type==='number'||e.type==='range'){{ e.value=e.min||2; e.dispatchEvent(new Event('input',{{bubbles:true}})); e.dispatchEvent(new Event('change',{{bubbles:true}})); }} else e.click(); }})()")
                            pg.wait_for_timeout(30)
                    # close any sheet/modal that opened
                    pg.evaluate("document.querySelectorAll('.sheet:not([hidden]) .close, dialog[open] .close').forEach(c=>c.click()); document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
                done+=1
            except Exception as ex:
                out.append(f'PYERR {ctxlabel[0]}: {str(ex)[:150]}')
        return done
    for t in TABS:
        ctxlabel[0]=f'open {t}'
        pg.evaluate(f"document.getElementById('tab{t}').click()"); pg.wait_for_timeout(500)
        pane = pg.evaluate(f"'#'+document.getElementById('tab{t}').getAttribute('aria-controls')")
        pg.evaluate(f"document.querySelectorAll('{pane} details').forEach(d=>d.open=true)")
        overflow(t)
        if t=='World':
            modes = pg.evaluate("WORLD_MODES.map(m=>m[0])")
            for m in modes:
                ctxlabel[0]=f'world mode {m}'
                pg.evaluate(f"(() => {{ const e=document.getElementById('w_{m}'); if (!e.checked) e.click(); }})()")
                pg.wait_for_timeout(300); pg.evaluate("document.querySelectorAll('#paneWorld details').forEach(d=>d.open=true)")
                overflow(f'World/{m}')
                pg.evaluate("window._skipW = 1")
                d = sweep(pane+' #wMain', f'World/{m}', 150, tab='World'); out.append(f'World/{m}: exercised {d}')
        else:
            d = sweep(pane, t, tab=t)
            out.append(f'{t}: exercised {d} controls')
        # play for a second then stop via the play button
        pg.evaluate("document.querySelectorAll('.play').forEach(()=>0)")
    ctxlabel[0]='settings'
    pg.evaluate("document.getElementById('openSettings').click()"); pg.wait_for_timeout(300); overflow('Settings')
    out.append('Settings: exercised %d' % sweep('#paneSettings','Settings', tab='SETTINGS'))
    pg.evaluate("setTimeout(()=>{throw new Error('canary')},0)"); pg.wait_for_timeout(100)
    ctxlabel[0]='reload'
    __pre = pg.evaluate('[...__T]')
    pg.reload(); pg.wait_for_timeout(1500)
    for t in TABS:
        ctxlabel[0]=f'after reload {t}'; pg.evaluate(f"document.getElementById('tab{t}').click()"); pg.wait_for_timeout(300)
    seen=set()
    for e in errs:
        k=(e[1],e[2]); 
        if k in seen: continue
        seen.add(k); out.append(f'ERR [{e[0]}] {e[1]}: {e[2]}')
    import json; json.dump(sorted(set(pg.evaluate("[...__T]")) | set(__pre)), open(f'{TMP}/strings_{W}.json','w'), ensure_ascii=False, indent=0)
print('\n'.join(out))
