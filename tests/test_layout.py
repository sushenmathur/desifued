from playwright.sync_api import sync_playwright
import os, pathlib
URL = os.environ.get('DESI_FEUD_URL') or (pathlib.Path(__file__).resolve().parents[1] / 'desi-feud.html').as_uri()
OUT = pathlib.Path(os.environ.get('DESI_FEUD_SHOTS', '/tmp'))
JS_SMALL = """() => [...document.querySelectorAll('button, summary')].filter(b => { const r=b.getBoundingClientRect(); const s=getComputedStyle(b); return r.width>0 && s.display!=='none' && (r.height<44 || r.width<44); }).map(b => (b.id||b.className||b.textContent).slice(0,30) + ' ' + Math.round(b.getBoundingClientRect().width)+'x'+Math.round(b.getBoundingClientRect().height))"""
BAD = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for w,h in [(320,568),(375,667),(390,844)]:
        ctx = b.new_context(viewport={'width':w,'height':h}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg = ctx.new_page(); pg.goto(URL); pg.evaluate("localStorage.clear()"); pg.reload()
        results = []
        def chk(label):
            sw = pg.evaluate("document.documentElement.scrollWidth"); 
            results.append((label, sw <= w, sw))
        chk('r1')
        pg.screenshot(path=str(OUT) + f'/s_{w}_r1.png')
        small = pg.evaluate(JS_SMALL)
        # play into double round with found answers + strikes
        pg.click('#c-next'); pg.click('#c-next')   # round 3 = double (5-round game)
        pg.click('#answers [data-i="0"]'); pg.click('#answers [data-i="3"]')
        pg.wait_for_timeout(700)  # dock ignores taps for 650 ms after a round/phase change (by design)
        for _ in range(3): pg.click('#dockInner [data-action="strike"]'); pg.wait_for_timeout(50)
        pg.wait_for_timeout(1100); pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(300)
        chk('r3 strikes'); pg.screenshot(path=str(OUT) + f'/s_{w}_r3strikes.png')
        pg.wait_for_timeout(700); pg.click('#dockInner [data-action="steal"]'); pg.wait_for_timeout(1300)
        chk('r3 steal'); pg.screenshot(path=str(OUT) + f'/s_{w}_r3steal.png')
        small += pg.evaluate(JS_SMALL)
        pg.click('#answers [data-i="1"]'); pg.wait_for_timeout(1300); pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(300)
        chk('r3 stolen'); pg.screenshot(path=str(OUT) + f'/s_{w}_r3stolen.png')
        # controls area
        pg.evaluate("document.querySelector('.section-title').scrollIntoView()"); pg.wait_for_timeout(300)
        pg.screenshot(path=str(OUT) + f'/s_{w}_controls.png')
        # adjust sheet
        pg.click('#c-plus'); pg.wait_for_timeout(300); chk('adjust'); pg.screenshot(path=str(OUT) + f'/s_{w}_adjust.png')
        small += pg.evaluate(JS_SMALL)
        pg.click('#adjModal [data-action="closeModal"]')
        # round 12 long answer
        for _ in range(2): pg.click('#c-next')   # round 5 = double final
        pg.wait_for_timeout(800); chk('r5'); pg.screenshot(path=str(OUT) + f'/s_{w}_r5.png', full_page=True)
        # final
        pg.click('#c-next')
        pg.wait_for_timeout(1500); chk('final'); pg.screenshot(path=str(OUT) + f'/s_{w}_final.png')
        print(w, results)
        print('  small targets:', sorted(set(small)))
        BAD += [(w, r) for r in results if not r[1]] + [(w, 'small', t) for t in set(small)]
        ctx.close()

print('LAYOUT FAILURES:', BAD if BAD else 'none')
raise SystemExit(1 if BAD else 0)
