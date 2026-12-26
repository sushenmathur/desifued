"""'Ding and Flip' answer reveal on players' phones (live, through server.mjs).

Board: 5 blue panels showing only their numbers; no answer text on the phone. A correct answer on the host
flips that panel (dfFlip, ending face-down at rotateX 180°) on every phone and plays exactly one ding,
timed to land after the flip starts (mid-turn). A quick second reveal doesn't cut the first flip short.
Strikes don't ding; undo flips the panel back and removes the answer; a steal flips with the steal
fanfare (no ding); at round end the rest flip open one by one (staggered) as NOT FOUND, without a ding.
Reduced motion: no flip animation but the answer still opens and dings. 320 px: the library's longest
answer fits its panel without sideways scroll.
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib, socket, subprocess, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
LIB = json.loads((ROOT / 'tests' / 'fixtures' / 'desi-feud-library-top5.json').read_text(encoding='utf-8'))
FAM1 = next(p for p in LIB['packs'] if p['id'] == 'family-v2')['rounds']
R1 = FAM1[0]                                   # first game, round 1 = family-v2 question 1
LONG = max((r for r in FAM1), key=lambda r: max(len(t) for t, _ in r['a']))   # longest answer in the set
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra != '' else ''))
    if not cond: fails.append(name)

SPY = """
window.__sfx = []; window.__flips = [];
addEventListener('desifeud:sfx', e => __sfx.push([e.detail, performance.now()]));
document.addEventListener('animationstart', e => { if (e.animationName === 'dfFlip' || e.animationName === 'dfUnflip') {
  const li = e.target.closest('li'); __flips.push([e.animationName, li && +li.dataset.i, performance.now()]); } }, true);
"""
s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
env = dict(os.environ, PORT=str(port), HOST='127.0.0.1'); env.pop('HOST_PIN', None)
proc = subprocess.Popen(['node', str(ROOT / 'server.mjs')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
BASE = f'http://127.0.0.1:{port}'
try:
    for _ in range(100):
        try: urllib.request.urlopen(BASE + '/healthz', timeout=0.5); break
        except Exception: time.sleep(0.05)
    with sync_playwright() as p:
        b = p.chromium.launch(); errs = []
        H = b.new_context(viewport={'width': 390, 'height': 844}).new_page()
        H.goto(BASE + '/host'); H.evaluate('localStorage.clear()'); H.reload()
        H.wait_for_function("document.querySelector('#mpLive').classList.contains('on')")
        hdock = lambda a: (H.wait_for_timeout(700), H.click(f'#dockInner [data-action="{a}"]'))

        def phone(name, w=390, h=844, rm='no-preference'):
            c = b.new_context(viewport={'width': w, 'height': h}, reduced_motion=rm); c.add_init_script(SPY)
            pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(BASE + '/'); pg.fill('#jname', name); pg.click('#jbtn'); pg.wait_for_selector('#gameView:not([hidden])')
            return pg
        P1, P2 = phone('SuPar'), phone('Raj')
        RM = phone('Anu', rm='reduce')
        hdock('startGame')
        if H.is_visible('#startModal'): H.click('#startYes')
        hdock('faceGo')
        P1.wait_for_function(f"document.querySelector('#question').textContent === {json.dumps(R1['q'])}")

        m22 = lambda pg, i: pg.evaluate(f"new DOMMatrix(getComputedStyle(document.querySelector('#tiles [data-i=\"{i}\"] .df-in')).transform).m22")
        sfx = lambda pg: [n for n, _ in pg.evaluate('__sfx')]

        # ---------- the board ----------
        check('board: 5 hidden panels', P1.eval_on_selector_all('#tiles .tile.hid', 'e => e.length') == 5)
        check('board: panels show only their numbers 1–5', P1.eval_on_selector_all('#tiles .df-front .df-num', 'e => e.map(x => x.textContent)') == ['1', '2', '3', '4', '5'])
        check('board: no answer text on the phone', not any(t in P1.content() for t, _ in R1['a']))
        check('board: back faces empty, labelled hidden', P1.eval_on_selector_all('#tiles .df-back', 'e => e.every(x => x.textContent === "")') and P1.get_attribute('#tiles [data-i="2"]', 'aria-label') == 'Answer 3: hidden')
        check('board: panels face up (number side)', abs(m22(P1, 0) - 1) < 0.01)

        # ---------- correct answer: ding and flip ----------
        for pg in (P1, P2, RM): pg.evaluate('__sfx.length = 0; __flips.length = 0')
        H.click('#answers [data-i="0"]')
        P1.wait_for_selector('#tiles [data-i="0"].found'); P1.wait_for_timeout(1100); P2.wait_for_timeout(50)
        t, pts = R1['a'][0]
        flips = P1.evaluate('__flips'); dings = P1.evaluate('__sfx')
        check('reveal: panel 1 flips (dfFlip) on the player phone', [f[:2] for f in flips] == [['dfFlip', 0]], flips)
        check('reveal: back shows the answer and points', t in P1.text_content('#tiles [data-i="0"] .df-back') and P1.text_content('#tiles [data-i="0"] .tpts') == str(pts))
        check('reveal: panel ends face-down (answer side showing)', abs(m22(P1, 0) + 1) < 0.01, m22(P1, 0))
        check('reveal: exactly one ding', [n for n, _ in dings] == ['ding'], dings)
        delay = dings[0][1] - flips[0][2] if dings and flips else -1
        check('reveal: the ding lands mid-flip (200–600 ms after the flip starts)', 200 <= delay <= 600, round(delay))
        check('reveal: aria-label reads the answer', P1.get_attribute('#tiles [data-i="0"]', 'aria-label') == f'Answer 1: {t}, {pts} points to TEAM MASALA')
        check('reveal: other panels untouched', P1.eval_on_selector_all('#tiles .tile.hid', 'e => e.length') == 4 and not any(a in P1.content() for a, _ in R1['a'][1:]))
        check('reveal: second phone flips and dings too', 'found' in P2.get_attribute('#tiles [data-i="0"]', 'class') and sfx(P2) == ['ding'] and abs(m22(P2, 0) + 1) < 0.01)
        check('reduced motion: no flip animation, answer opens, ding still plays', RM.evaluate('__flips') == [] and abs(m22(RM, 0) + 1) < 0.01 and sfx(RM) == ['ding'])

        # ---------- quick second reveal doesn't cut the first flip short ----------
        H.click('#answers [data-i="1"]'); P1.wait_for_selector('#tiles [data-i="1"].found'); P1.wait_for_timeout(120)
        P1.evaluate("window.__keep = document.querySelector('#tiles [data-i=\"1\"]')")
        H.click('#answers [data-i="2"]'); P1.wait_for_selector('#tiles [data-i="2"].found'); P1.wait_for_timeout(30)
        keep = P1.evaluate("() => { const t = document.querySelector('#tiles [data-i=\"1\"]'); return [t === window.__keep, t.querySelector('.df-in').getAnimations().some(a => a.playState === 'running')]; }")
        check('quick second reveal: first panel keeps its flip (same element, still animating)', keep == [True, True], keep)
        P1.wait_for_timeout(1000)

        # ---------- strike: no ding ----------
        P1.evaluate('__sfx.length = 0; __flips.length = 0')
        hdock('strike'); P1.wait_for_timeout(700)
        check('strike: buzzer, no ding, no flips', sfx(P1) == ['buzz'] and P1.evaluate('__flips') == [], (sfx(P1), P1.evaluate('__flips')))

        # ---------- undo: flips back ----------
        P1.evaluate('__sfx.length = 0; __flips.length = 0')
        H.wait_for_timeout(700); H.click('#c-undo')
        P1.wait_for_selector('#tiles [data-i="2"].hid'); P1.wait_for_timeout(700)
        check('undo: panel 3 flips back (dfUnflip) and the answer leaves the phone', [f[:2] for f in P1.evaluate('__flips')] == [['dfUnflip', 2]] and R1['a'][2][0] not in P1.content(), P1.evaluate('__flips'))
        check('undo: panel face up again, no ding', abs(m22(P1, 2) - 1) < 0.01 and 'ding' not in sfx(P1))

        # ---------- steal: fanfare instead of ding, then the rest flip open one by one ----------
        hdock('strike'); hdock('strike'); hdock('strike'); hdock('steal'); P1.wait_for_timeout(500)
        P1.evaluate('__sfx.length = 0; __flips.length = 0')
        H.click('#answers [data-i="3"]')
        P1.wait_for_selector('#tiles [data-i="3"].found'); P1.wait_for_timeout(1600)
        check('steal: panel flips with the steal fanfare, no ding', 'steal' in sfx(P1) and 'ding' not in sfx(P1) and 'df-stolen' in P1.get_attribute('#tiles [data-i="3"]', 'class'), sfx(P1))
        missed = [f for f in P1.evaluate('__flips') if f[1] in (2, 4)]
        check('round end: unfound answers flip open as NOT FOUND', P1.eval_on_selector_all('#tiles .tile.missed', 'e => e.length') == 2 and P1.text_content('#tiles [data-i="4"] .tstat') == 'NOT FOUND' and len(missed) == 2)
        delays = P1.eval_on_selector_all('#tiles .tile.missed', "e => e.map(x => getComputedStyle(x.querySelector('.df-in')).animationDelay)")
        check('round end: they open one by one (staggered)', delays == ['0s', '0.18s'], delays)

        # ---------- 320 px: the longest answer fits its panel ----------
        st = json.loads(H.evaluate("localStorage.getItem('desi-feud-v1')"))
        H.click('#c-next'); H.wait_for_timeout(300)
        st = json.loads(H.evaluate("localStorage.getItem('desi-feud-v1')"))
        st['qids'][1] = LONG['id']; st['qids'] = list(dict.fromkeys(st['qids']))
        if len(st['qids']) == 5:
            H.evaluate("s => localStorage.setItem('desi-feud-v1', s)", json.dumps(st)); H.reload()
            H.wait_for_function("document.querySelector('#mpLive').classList.contains('on')")
        small = phone('Mini', 320, 568)
        small.wait_for_function(f"document.querySelector('#rnum').textContent.includes('ROUND 2')")
        if H.is_visible('#dockInner [data-action="faceGo"]'): hdock('faceGo')
        for i in range(5): H.click(f'#answers [data-i="{i}"]')
        small.wait_for_timeout(1500)
        fit = small.evaluate("() => [...document.querySelectorAll('#tiles .df-back')].every(f => f.scrollHeight <= f.getBoundingClientRect().height + 1)")
        longest = max(len(t) for t, _ in LONG['a'])
        check(f'320 px: every answer fits its panel (incl. a {longest}-character one), no sideways scroll',
              fit and small.evaluate('document.documentElement.scrollWidth') <= 320 and LONG['q'] == small.text_content('#question'), small.text_content('#question'))
        check('no JS errors on the phones', not errs, errs)
        b.close()
finally:
    proc.kill()

print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
