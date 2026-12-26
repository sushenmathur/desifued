"""Face-off scoring: the better face-off answer takes both teams' face-off points.

The face-off is the round's first answer (unless it's number 1, which wins outright) plus the other team's reply
straight after a SWITCH. A higher-ranked reply moves the first team's points across; a lower one scores for the
first team and hands play back to it. A wrong reply hands play back with no strike. Later switches move nothing. Undo
gives the points back, a steal afterwards takes the right total, double rounds move doubled points, a reload
keeps it, and the host, a player's phone and the TV all agree (live, through server.mjs).
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib, socket, subprocess, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
R = next(p for p in json.loads((ROOT / 'tests' / 'fixtures' / 'desi-feud-library-top5.json').read_text(encoding='utf-8'))['packs'] if p['id'] == 'family-v2')['rounds']
P = [[a[1] for a in r['a']] for r in R]
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra != '' else ''))
    if not cond: fails.append(name)
s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
BASE = f'http://127.0.0.1:{port}'
env = dict(os.environ, PORT=str(port), HOST='127.0.0.1'); env.pop('HOST_PIN', None)
proc = subprocess.Popen(['node', str(ROOT / 'server.mjs')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(100):
        try: urllib.request.urlopen(BASE + '/healthz', timeout=0.5); break
        except Exception: time.sleep(0.05)
    with sync_playwright() as p:
        b = p.chromium.launch(); errs = []
        def page(url, w=390, h=844):
            g = b.new_context(viewport={'width': w, 'height': h}).new_page(); g.on('pageerror', lambda e: errs.append(str(e))); g.goto(url); return g
        O = page((ROOT / 'desi-feud.html').as_uri())
        def new(): O.evaluate('localStorage.clear()'); O.reload()
        ans = lambda i: O.click(f'#answers [data-i="{i}"]')
        def dock(a): O.wait_for_timeout(700); O.click(f'#dockInner [data-action="{a}"]')
        sw = lambda: O.click('#c-swap')
        sc = lambda g=O: (int(g.text_content('#tile-masala .tscore')), int(g.text_content('#tile-tadka .tscore')))
        p1 = P[0]

        # ---------- better reply (MASALA starts) ----------
        new(); ans(2); sw()
        check('switching alone moves nothing', sc() == (p1[2], 0), sc())
        ans(0)
        check('top answer in reply takes both answers’ points', sc() == (0, p1[2] + p1[0]), sc())
        check('both answers now show the winning team', all('TADKA' in O.text_content(f'#answers [data-i="{i}"] .fstat') for i in (0, 2)))
        check('the winning team plays on', 'active' in O.get_attribute('#tile-tadka', 'class'))
        O.reload(); check('a reload keeps it', sc() == (0, p1[2] + p1[0]), sc())
        O.click('#c-undo'); check('undo gives the first team its points back', sc() == (p1[2], 0) and 'MASALA' in O.text_content('#answers [data-i="2"] .fstat'), sc())
        ans(1); check('a higher reply that isn’t number 1 also takes both', sc() == (0, p1[2] + p1[1]), sc())
        # later switch, then steal
        sw(); ans(3); check('a later switch moves nothing', sc() == (p1[3], p1[2] + p1[1]), sc())
        O.click('#c-undo'); sw()
        for _ in range(3): dock('strike')
        check('steal offer is the full face-off total', str(p1[2] + p1[1]) in O.text_content('#banner'), O.text_content('#banner'))
        dock('steal'); ans(0)
        check('steal after the face-off takes the right total', sc() == (p1[2] + p1[1] + p1[0], 0), sc())
        O.click('#c-undo'); check('undoing the steal keeps the face-off result', sc() == (0, p1[2] + p1[1]), sc())

        # ---------- replies that move nothing ----------
        active = lambda t: 'active' in O.get_attribute(f'#tile-{t}', 'class')
        new(); ans(1); sw(); ans(3); both = p1[1] + p1[3]
        check('lower reply: the first team takes both answers’ points', sc() == (both, 0), sc())
        check('lower reply: play goes back to the first team by itself', active('masala') and not active('tadka'))
        check('lower reply: the panel names the first team', 'MASALA' in O.text_content('#answers [data-i="3"] .fstat'))
        O.reload(); check('lower reply: a reload keeps it', sc() == (both, 0) and active('masala'), sc())
        O.click('#c-undo'); check('lower reply: undo removes it and hands the reply back', sc() == (p1[1], 0) and active('tadka'), sc())
        ans(0); check('…and a higher reply then wins', sc() == (0, p1[1] + p1[0]) and active('tadka'), sc())
        new(); ans(1); sw(); ans(3); sw(); ans(0)
        check('after the face-off, a switch (pass) moves nothing', sc() == (both, p1[0]) and active('tadka'), sc())
        new(); ans(1); sw(); ans(3)
        for _ in range(3): dock('strike')
        dock('steal'); ans(0); check('steal after a lower reply takes both answers’ points', sc() == (0, both + p1[0]), sc())
        new(); ans(0); sw(); ans(2)
        check('number 1 wins outright: a switch after it isn’t a face-off reply', sc() == (p1[0], p1[2]) and active('tadka'), sc())
        strikes = lambda: O.eval_on_selector_all('#strikes .x.on', 'e => e.length')
        new(); ans(2); sw(); O.wait_for_timeout(700)
        check('wrong reply: the dock says where play goes, not STRIKE', 'WRONG' in O.text_content('#dockInner [data-action="strike"]') and 'MASALA' in O.text_content('#dockInner [data-action="strike"]'), O.text_content('#dockInner'))
        O.set_viewport_size({'width': 320, 'height': 568}); O.wait_for_timeout(100)
        check('wrong reply: dock fits at 320 px', O.evaluate("document.documentElement.scrollWidth <= 320 && [...document.querySelectorAll('#dockInner button')].every(b => b.scrollWidth <= b.clientWidth + 1 && b.getBoundingClientRect().right <= 320 && b.offsetHeight >= 44)"))
        O.set_viewport_size({'width': 390, 'height': 844})
        O.click('#dockInner [data-action="strike"]'); O.evaluate("document.querySelector('#dockInner [data-action=\"strike\"]').click()")
        check('wrong reply: no strike (even on a double tap), play back to the first team, points kept', strikes() == 0 and active('masala') and sc() == (p1[2], 0), (strikes(), sc()))
        O.reload(); check('wrong reply: a reload keeps it', strikes() == 0 and active('masala') and sc() == (p1[2], 0))
        dock('strike'); check('the next wrong answer is strike 1 as normal', strikes() == 1 and active('masala'))
        O.click('#c-reset'); sw(); ans(0); check('after a wrong reply, a later switch moves nothing', sc() == (p1[2], p1[0]) and active('tadka'), sc())
        new(); ans(2); sw(); dock('strike'); O.click('#c-undo')
        check('undo after a wrong reply hands the reply back', active('tadka') and sc() == (p1[2], 0) and strikes() == 0)
        ans(0); check('…and a higher reply then wins', sc() == (0, p1[2] + p1[0]), sc())
        new(); sw(); dock('strike'); check('a wrong answer before anything is found is still a strike', strikes() == 1)
        new(); ans(0); sw(); dock('strike'); check('after a number 1 answer, a wrong answer is still a strike', strikes() == 1)
        new(); ans(2); ans(0); check('same team answering twice: just adds up', sc() == (p1[2] + p1[0], 0), sc())
        new(); ans(2); ans(3); sw(); ans(0); check('switch after two answers moves nothing', sc() == (p1[2] + p1[3], p1[0]), sc())

        # ---------- undo takes back strikes given after the answer ----------
        wrong = lambda: 'WRONG' in O.text_content('#dockInner')
        new(); ans(2); dock('strike'); O.click('#c-undo')
        check('undoing an answer removes the strike given after it', strikes() == 0 and sc() == (0, 0), strikes())
        check('…and says so', 'strike' in O.text_content('#toast'), O.text_content('#toast'))
        ans(2); sw(); check('…so the next face-off reply gets WRONG, not STRIKE', wrong())
        new(); dock('strike'); ans(2); dock('strike'); O.reload(); O.click('#c-undo')
        check('a strike from before the answer stays (also after a reload)', strikes() == 1, strikes())
        new(); dock('strike'); dock('strike'); ans(2); O.click('#c-reset'); dock('strike'); O.click('#c-undo')
        check('strikes reset after the answer: a newer strike still goes', strikes() == 0, strikes())
        new(); ans(2); sw(); dock('strike'); dock('strike'); O.click('#c-undo')
        check('undoing a WRONG removes the strike after it and hands the reply back', strikes() == 0 and wrong() and active('tadka'))
        new(); ans(0)
        for _ in range(3): dock('strike')
        dock('steal'); O.click('#c-undo')
        check('undoing the answer during a steal ends the steal', strikes() == 0 and active('masala') and 'STEAL' not in O.text_content('#dockInner'), O.text_content('#dockInner'))
        new(); O.click('#c-plus'); O.click('#adjChips [data-v="20"]'); O.click('#adjApply'); dock('strike'); O.click('#c-undo')
        check('undoing a manual points change leaves strikes alone', strikes() == 1 and sc() == (0, 0), (strikes(), sc()))

        # ---------- double round, other direction ----------
        new(); O.click('#c-next'); O.click('#c-next'); d = P[2]
        O.click('#tile-tadka'); ans(4); sw(); ans(0)
        check('round 3: doubled points move, TADKA to MASALA', sc() == (2 * (d[4] + d[0]), 0), sc())

        # ---------- live: host, phone and TV agree ----------
        H = page(BASE + '/host'); H.wait_for_function("document.querySelector('#mpLive').classList.contains('on')")
        T = page(BASE + '/tv', 1280, 720); ph = []
        for n in ('Priya', 'Raj'):
            g = page(BASE + '/'); g.fill('#jname', n); g.click('#jbtn'); g.wait_for_selector('#gameView:not([hidden])'); ph.append(g)
        H.wait_for_function("document.querySelectorAll('#mpPanel .mp-pl').length === 2")
        for a in ('startGame', 'faceGo'): H.wait_for_timeout(700); H.click(f'#dockInner [data-action="{a}"]')
        ph[0].wait_for_selector('#bzbtn', state='visible'); ph[0].click('#bzbtn')
        H.wait_for_function("document.querySelector('#mpBuzz').textContent.includes('buzzed first')")
        first = 'masala' if 'active' in H.get_attribute('#tile-masala', 'class') else 'tadka'
        tot = p1[2] + p1[0]; want = (0, tot) if first == 'masala' else (tot, 0)
        for g in (T, ph[1]): g.evaluate("window.__s = []; addEventListener('desifeud:sfx', e => __s.push(e.detail))")
        H.click('#answers [data-i="2"]'); H.click('#c-swap'); H.wait_for_timeout(700); H.click('#dockInner [data-action="strike"]'); T.wait_for_timeout(700)
        check('live: a wrong reply buzzes and flashes ❌ on phone and TV, with no strike', all('buzz' in g.evaluate('__s') and g.eval_on_selector_all('#strikes .x.on', 'e => e.length') == 0 and '❌' in g.text_content('#flash') for g in (T, ph[1])))
        H.click('#c-undo'); H.click('#answers [data-i="0"]')
        T.wait_for_selector('#tiles [data-i="0"].found'); ph[1].wait_for_selector('#tiles [data-i="0"].found')
        tv = lambda: (int(T.text_content('#score-masala')), int(T.text_content('#score-tadka')))
        check('live: host, phone and TV show the same moved points', sc(H) == want and sc(ph[1]) == want and tv() == want, (sc(H), sc(ph[1]), tv()))
        win = 'TADKA' if first == 'masala' else 'MASALA'
        check('live: both panels name the winning team on phone and TV', all(win in g.text_content(f'#tiles [data-i="{i}"] .tstat') for g in (T, ph[1]) for i in (0, 2)))
        check('live: round pot is unchanged by the move', T.text_content('#pot') == str(tot))
        check('How to play explains it', 'the higher answer wins both teams’ points' in ph[0].text_content('#rules'))
        check('no JS errors', not errs, errs); b.close()
finally: proc.kill()
print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
