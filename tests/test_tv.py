"""TV view (/tv): a display-only board for the shared screen, driven live through server.mjs.

Checks: QR code and address to join; never counted as a player; the question stays off the TV until
BUZZER ON, and unrevealed answers never reach it (page AND raw event stream); flips, strikes, steal, undo,
skip and a full 5-round game follow the host; sounds; recovery after the server restarts; the host
reloading mid face-off doesn't leak the question; fits 720p, 1080p and 4K with the longest text and
a full house; reduced motion; no requests outside the game server.
The QR check needs `pip install opencv-python-headless`; without it that one check is skipped (and says so).
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib, socket, subprocess, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
SHOTS = os.environ.get('DESI_FEUD_SHOTS', '/tmp')
LIB = json.loads((ROOT / 'tests' / 'fixtures' / 'desi-feud-library-top5.json').read_text(encoding='utf-8'))
ROUNDS = next(p for p in LIB['packs'] if p['id'] == 'family-v2')['rounds']
ALLQ = [r for p in LIB['packs'] for r in p['rounds']]
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra != '' else ''))
    if not cond: fails.append(name)

SPY = """
window.__sfx = []; window.__flips = []; window.__raw = [];
addEventListener('desifeud:sfx', e => __sfx.push(e.detail));
document.addEventListener('animationstart', e => { if (/^df(Flip|Unflip)$/.test(e.animationName)) __flips.push([e.animationName, +e.target.closest('li').dataset.i]); }, true);
const ES = window.EventSource;
window.EventSource = class extends ES { constructor(u) { super(u); this.addEventListener('state', e => __raw.push(e.data)); } };
"""
s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
BASE = f'http://127.0.0.1:{port}'
def serve():
    env = dict(os.environ, PORT=str(port), HOST='127.0.0.1'); env.pop('HOST_PIN', None)
    pr = subprocess.Popen(['node', str(ROOT / 'server.mjs')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try: urllib.request.urlopen(BASE + '/healthz', timeout=0.5); return pr
        except Exception: time.sleep(0.05)
    pr.kill(); raise SystemExit('server did not start')
def post(path, body):
    rq = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), headers={'content-type': 'application/json'})
    return json.loads(urllib.request.urlopen(rq, timeout=3).read())

FIT = """() => { const bad = []; const de = document.documentElement;
  if (de.scrollWidth > innerWidth || de.scrollHeight > innerHeight) bad.push(['page', de.scrollWidth, de.scrollHeight]);
  for (const e of document.querySelectorAll('[data-fit], #tiles .df-back, .tv-team, #banner, #lobbyTeams > *')) {
    const r = e.getBoundingClientRect(); if (!r.width) continue;
    if (r.left < -1 || r.top < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1) bad.push(['off-screen', e.id || e.className, r.right, r.bottom]);
    if (e.scrollHeight > e.clientHeight + 2 || e.scrollWidth > e.clientWidth + 2) bad.push(['clipped', e.id || e.className, e.scrollHeight, e.clientHeight]);
  } return bad; }"""

proc = serve()
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); errs = []; ext = []
        H = b.new_context(viewport={'width': 390, 'height': 844}).new_page()
        H.goto(BASE + '/host'); H.evaluate('localStorage.clear()'); H.reload()
        H.wait_for_function("document.querySelector('#mpLive').classList.contains('on')")
        hdock = lambda a: (H.wait_for_timeout(700), H.click(f'#dockInner [data-action="{a}"]'))
        def tv(w=1280, h=720, rm='no-preference'):
            c = b.new_context(viewport={'width': w, 'height': h}, reduced_motion=rm); c.add_init_script(SPY)
            pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('request', lambda r: ext.append(r.url) if not r.url.startswith((BASE, 'data:')) else None)
            pg.goto(BASE + '/tv'); pg.wait_for_function("document.querySelector('#live').classList.contains('on')")
            return pg
        def phone(name):
            pg = b.new_context(viewport={'width': 390, 'height': 844}).new_page()
            pg.goto(BASE + '/'); pg.fill('#jname', name); pg.click('#jbtn'); pg.wait_for_selector('#gameView:not([hidden])')
            return pg
        T = tv()

        # ---------- lobby ----------
        check('host panel shows the TV address', H.text_content('#mpTvUrl') == BASE + '/tv', H.text_content('#mpTvUrl'))
        T.wait_for_selector('#lobby:not([hidden])')
        check('lobby: join address is on screen', T.text_content('#lobby .tv-addr').strip() == BASE.replace('http://', ''))
        T.locator('#lobby .tv-qr').screenshot(path=f'{SHOTS}/tv_qr.png')
        try:
            import cv2
            got = cv2.QRCodeDetector().detectAndDecode(cv2.imread(f'{SHOTS}/tv_qr.png'))[0]
            check('lobby: QR code scans to the join page', got == BASE + '/', got)
        except ImportError: print('SKIP QR scan (pip install opencv-python-headless)')
        H.wait_for_timeout(300)
        check('a TV is never counted as a player', H.eval_on_selector_all('#mpPanel .mp-pl', 'e => e.length') == 0 and H.text_content('#mpTotal').startswith('Waiting'))
        P1, P2 = phone('Priya'), phone('Raj')
        T.wait_for_function("document.querySelectorAll('#lobbyTeams .tv-pl').length === 2")
        check('lobby: both players listed in their teams', all(n in T.text_content('#lobbyTeams') for n in ('Priya', 'Raj')))
        check('lobby: nothing about the round is sent before START', ROUNDS[0]['q'] not in ''.join(T.evaluate('__raw')))
        T.screenshot(path=f'{SHOTS}/tv_lobby.png')
        check('sound prompt shows until the TV remote or mouse is used', T.is_visible('#sndChip') or T.evaluate('new AudioContext().state') == 'running')
        T.keyboard.press('Enter'); T.wait_for_timeout(400)
        check('sound prompt goes after one press', T.is_hidden('#sndChip'))

        # ---------- face-off ----------
        q, A = ROUNDS[0]['q'], ROUNDS[0]['a']
        raw = lambda: ''.join(T.evaluate('__raw'))
        hdock('startGame'); T.wait_for_selector('#play:not([hidden])')
        T.wait_for_function("document.querySelector('#banner').textContent.includes('FACE-OFF')")
        check('face-off: both nominees named', all(n in T.text_content('#banner') for n in ('Priya', 'Raj')))
        check('face-off: question not on the TV or in its data before BUZZER ON', q not in T.content() and q not in raw())
        H.reload(); H.wait_for_function("document.querySelector('#mpLive').classList.contains('on')"); H.wait_for_timeout(800)
        check('host reload mid face-off doesn’t leak the question', q not in raw() and q not in T.content())
        hdock('faceGo'); T.wait_for_function(f"document.querySelector('#question').textContent === {json.dumps(q)}")
        check('BUZZER ON shows the question', True)
        check('5 numbered panels, no answers on the page or in the data', T.eval_on_selector_all('#tiles .tile.hid', 'e => e.length') == 5 and not any(a in T.content() or a in raw() for a, _ in A))
        P2.wait_for_selector('#bzbtn', state='visible'); P2.click('#bzbtn')
        T.wait_for_function("document.querySelector('#banner').textContent.includes('Raj buzzed first')")
        check('buzz winner on the TV, with one buzz-in sound', T.evaluate('__sfx') == ['buzzin'], T.evaluate('__sfx'))

        # ---------- reveal, strike, undo, steal ----------
        clear = lambda: T.evaluate('__sfx.length = 0; __flips.length = 0')
        clear(); H.click('#answers [data-i="0"]'); T.wait_for_selector('#tiles [data-i="0"].found'); T.wait_for_timeout(900)
        check('correct answer: panel flips with one ding and shows text and points', T.evaluate('__flips') == [['dfFlip', 0]] and T.evaluate('__sfx') == ['ding'] and A[0][0] in T.text_content('#tiles [data-i="0"]') and T.text_content('#tiles [data-i="0"] .tpts') == str(A[0][1]))
        check('the other answers still haven’t reached the TV', not any(a in raw() for a, _ in A[1:]))
        T.screenshot(path=f'{SHOTS}/tv_play.png')
        clear(); P3 = phone('Anu'); T.wait_for_function("document.querySelector('#play').textContent.includes('Anu')")
        check('someone joining mid-round appears, without replaying sounds or flips', T.evaluate('[__sfx, __flips]') == [[], []])
        hdock('undo'); T.wait_for_selector('#tiles [data-i="0"].hid')
        check('undo: the answer leaves the TV', A[0][0] not in T.content())
        H.click('#answers [data-i="0"]'); clear()
        for k in range(3): hdock('strike')
        T.wait_for_function("document.querySelectorAll('#strikes .x.on').length === 3")
        check('3 strikes shown with 3 buzzers and a steal chance', T.evaluate("__sfx.filter(x => x === 'buzz').length") == 3 and 'THREE STRIKES' in T.text_content('#banner'))
        hdock('steal'); T.wait_for_function("document.querySelector('#banner').textContent.includes('STEALING')")
        H.click('#answers [data-i="2"]'); T.wait_for_function("document.querySelector('#banner').textContent.includes('STOLEN')"); T.wait_for_timeout(900)
        check('steal: fanfare, and unfound answers open as NOT FOUND', 'steal' in T.evaluate('__sfx') and T.eval_on_selector_all('#tiles .tile.missed', 'e => e.length') == 3)
        same = lambda: [int(T.text_content(f'#score-{t}')) for t in ('masala', 'tadka')] == [int(H.text_content(f'#tile-{t} .tscore')) for t in ('masala', 'tadka')]
        check('scores match the host', same())

        # ---------- skip question ----------
        hdock('next'); T.wait_for_function("document.querySelector('#rnum').textContent.includes('ROUND 2')"); hdock('faceGo')
        T.wait_for_function(f"document.querySelector('#question').textContent === {json.dumps(ROUNDS[1]['q'])}")
        H.click('[data-action="skipAsk"]'); H.click('[data-action="skipYes"]')
        T.wait_for_function("document.querySelector('#question').classList.contains('q-hidden')")
        newq = H.text_content('#question')
        check('skip: old question gone, new one hidden until BUZZER ON', ROUNDS[1]['q'] not in T.content() and newq not in raw())
        hdock('faceGo'); T.wait_for_function(f"document.querySelector('#question').textContent === {json.dumps(newq)}")

        # ---------- server restart ----------
        proc.kill(); proc.wait(); T.wait_for_function("!document.querySelector('#live').classList.contains('on')")
        check('connection lost: TV says so and keeps the board up', 'RECONNECTING' in T.text_content('#live') and T.text_content('#question') == newq)
        time.sleep(1); proc = serve()
        T.wait_for_function("document.querySelector('#live').classList.contains('on')", timeout=20000)
        H.wait_for_function("document.querySelectorAll('#mpPanel .mp-pl').length === 3", timeout=20000)
        n = T.evaluate('__raw.length'); H.click('#answers [data-i="1"]')
        T.wait_for_selector('#tiles [data-i="1"].found', timeout=10000)
        check('after a server restart the TV catches up by itself', same())
        # A proxy error (e.g. Cloudflare 502) closes an EventSource for good: the TV must retry by itself.
        T.context.route('**/api/events*', lambda r: r.fulfill(status=502, body='bad gateway'))
        proc.kill(); proc.wait(); proc = serve(); T.wait_for_timeout(3500)
        T.context.unroute('**/api/events*')
        T.wait_for_function("document.querySelector('#live').classList.contains('on')", timeout=15000)
        check('recovers after a 502 from the tunnel', True)
        H.wait_for_function("document.querySelectorAll('#mpPanel .mp-pl').length === 3", timeout=20000); H.wait_for_timeout(500)

        # Restart during a pending face-off: phones are briefly off the list, the question must stay hidden.
        hdock('undo') if H.is_visible('#dockInner [data-action="undo"]') else None
        while 'ROUND 3' not in T.text_content('#rnum'): H.click('#c-next'); T.wait_for_timeout(300)
        q3 = H.text_content('#question')
        proc.kill(); proc.wait(); time.sleep(0.5); proc = serve()
        H.wait_for_function("document.querySelectorAll('#mpPanel .mp-pl').length === 3", timeout=20000); H.wait_for_timeout(1200)
        T.wait_for_function("document.querySelector('#live').classList.contains('on')", timeout=20000); T.wait_for_timeout(500)
        check('server restart mid face-off doesn’t leak the question', q3 not in raw() and T.eval_on_selector('#question', 'e => e.classList.contains("q-hidden")'))

        # ---------- rest of the game ----------
        check('round 3 shows double points', 'DOUBLE' in T.text_content('#badge'))
        for r in (3, 4, 5):
            T.wait_for_function(f"document.querySelector('#rnum').textContent.includes('ROUND {r}')")
            hdock('faceGo')
            for i in range(5): H.click(f'#answers [data-i="{i}"]')
            T.wait_for_function("document.querySelector('#banner').textContent.includes('BOARD CLEARED')")
            T.wait_for_timeout(900); check(f'round {r}: board cleared, scores match', same())
            if r == 5: check('round 5 badge is the final', 'FINAL ROUND' in T.text_content('#badge')); clear()
            hdock('next')
        T.wait_for_selector('#final:not([hidden])'); T.wait_for_timeout(300)
        check('final: winner matches the host, with the win tune', T.text_content('#winner') == H.text_content('#winner') and T.evaluate('__sfx') == ['win'])
        check('final fits 720p', not T.evaluate(FIT), T.evaluate(FIT)); T.screenshot(path=f'{SHOTS}/tv_final.png')
        T.reload(); T.wait_for_selector('#final:not([hidden])'); check('TV reload comes back to the same screen', T.is_visible('#winner'))
        check('TVs still not counted as players', H.eval_on_selector_all('#mpPanel .mp-pl', 'e => e.length') == 3)

        # ---------- fit: worst case at every size (server only, no host page) ----------
        H.context.close()
        for pg in (P1, P2, P3): pg.context.close()
        for i in range(37): post('/api/join', {'name': f'WWWWWWWWWWWWWWWWWW{i:02d}'})
        longq = max((r['q'] for r in ALLQ), key=len); longa = sorted((a[0] for r in ALLQ for a in r['a']), key=len)[-5:]
        def state(**k):
            v = dict(gid='fit', seq=time.time() * 1000, started=True, rating='18+', r=4, total=5, q=longq, x=2, fin=True, last=True, final=False,
                     scores={'masala': 1234, 'tadka': 1088}, winner='masala', strikes=2, maxStrikes=3, active='masala', phase='play', over=False, pot=200, amount=200, team='tadka',
                     tiles=[{'n': i + 1, 'text': t, 'pts': 188, 'team': 'masala', 'stolen': i == 0} for i, t in enumerate(longa)], buzz={'id': 'fit:4.0', 'open': False, 'winner': None})
            v.update(k); post('/api/state', v)
        W = 'W' * 20
        face = {'masala': {'pid': 'a', 'name': W}, 'tadka': {'pid': 'b', 'name': W}}
        cases = {'lobby': dict(started=False, q='', tiles=[]), 'play': {}, 'steal': dict(phase='strikes', strikes=3), 'won': dict(phase='stolen', over=True),
                 'faceoff': dict(q='', qHidden=True, buzz={'id': 'fit:4.1', 'open': False, 'pending': True, 'face': face}),
                 'buzzed': dict(strikes=0, buzz={'id': 'fit:4.2', 'open': False, 'winner': {'pid': 'a', 'name': W, 'team': 'tadka'}}), 'final': dict(final=True)}
        for w, h in ((1280, 720), (1920, 1080), (3840, 2160), (1024, 768), (960, 540)):
            state(); pg = tv(w, h); bad = []
            for name, k in cases.items():
                state(**k); pg.wait_for_timeout(900); bad += [(name, x) for x in pg.evaluate(FIT)]
                if w == 1280: pg.screenshot(path=f'{SHOTS}/tv_fit_{name}.png')
            check(f'{w}×{h}: every screen fits (longest text, 40 players)', not bad, bad[:6]); pg.context.close()

        # ---------- reduced motion ----------
        state(tiles=[{'n': i + 1} for i in range(5)]); RM = tv(rm='reduce'); RM.evaluate('__flips.length = 0'); state(); RM.wait_for_timeout(700)
        check('reduced motion: answers open without flipping', RM.evaluate('__flips') == [] and RM.eval_on_selector_all('#tiles .found', 'e => e.length') == 5)
        check('TV page loads nothing from outside the game server', not ext, ext)
        check('no JS errors on the TV', not errs, errs)
        b.close()
finally:
    proc.kill()
print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
