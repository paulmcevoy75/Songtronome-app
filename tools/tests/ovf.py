import pathlib, tempfile; ROOT = pathlib.Path(__file__).resolve().parents[2]; APP = (ROOT/'web'/'Songtronome.html').as_uri(); TMP = tempfile.gettempdir()
import sys
from playwright.sync_api import sync_playwright
L=sys.argv[1]; M=sys.argv[2] if len(sys.argv)>2 else 'carnatic'
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':400,'height':860})
    pg.add_init_script(f"try{{localStorage.setItem('songtronome_lang','{L}')}}catch(e){{}}")
    pg.goto(APP); pg.wait_for_timeout(1200)
    pg.click('#tabWorld'); pg.evaluate(f"document.getElementById('w_{M}').click()"); pg.wait_for_timeout(400)
    pg.evaluate("document.querySelectorAll('#paneWorld details').forEach(d=>d.open=true)"); pg.wait_for_timeout(300)
    print(pg.evaluate("""[...document.querySelectorAll('#paneWorld *')].filter(e=>e.offsetParent&&e.getBoundingClientRect().right>innerWidth+1).slice(0,12).map(e=>[e.tagName,e.id,e.className,Math.round(e.getBoundingClientRect().right),Math.round(e.getBoundingClientRect().width),(e.textContent||'').trim().slice(0,60)])"""))
    pg.screenshot(path=f'{TMP}/ovf_{L}.png',full_page=False)
