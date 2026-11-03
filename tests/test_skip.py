"""SKIP QUESTION (host): replace this round's question with a random one from the same category.

Offline: the skip confirms first; the round gets a new question from the category library that isn't
already in this game; the game still has 5 different questions; the skipped question goes back into the
library (dropped from the "already dealt" list, so a later game can use it); strikes reset; the round keeps
its double/final status (rounds 3 and 5 double, 5 final); blocked while the round has answers (works again
after undo); works on the final round; persists across reload. Live: players see the new question, and the
face-off restarts with the question hidden.
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib, socket, subprocess, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = os.environ.get('DESI_FEUD_URL') or (ROOT / 'desi-feud.html').as_uri()
LIB = {p['id']: p for p in json.loads((ROOT / 'tests' / 'fixtures' / 'desi-feud-library-top5.json').read_text(encoding='utf-8'))['packs']}
BYQ = {r['q']: r for s in ('family-v2', 'family-2') for r in LIB[s]['rounds']}   # Family category
QS = set(BYQ)
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra != '' else ''))
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True).new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.evaluate('localStorage.clear()'); pg.reload()
    state = lambda: json.loads(pg.evaluate("localStorage.getItem('desi-feud-v1')") or 'null')
    q = lambda: pg.text_content('#question')
    sc = lambda: (int(pg.text_content('#tile-masala .tscore')), int(pg.text_content('#tile-tadka .tscore')))
    def dock(a): pg.wait_for_timeout(700); pg.click(f'#dockInner [data-action="{a}"]')
    def walk():
        """The game's 5 questions in round order, then return to where we were."""
        r0 = (state() or {'r': 0})['r']
        for _ in range(5):
            if pg.is_enabled('#c-prev'): pg.click('#c-prev')
        out = []
        for r in range(5):
            out.append(q())
            if r < 4: pg.click('#c-next')
        for _ in range(4 - r0): pg.click('#c-prev')
        return out
    qid = lambda text: BYQ[text]['id']

    # ---------- round 1 ----------
    check('skip button shown and enabled on a fresh round', pg.is_visible('#c-skip') and pg.is_enabled('#c-skip'))
    game0 = walk()
    dock('strike')
    q1 = q()
    pg.click('#c-skip')
    check('skip asks to confirm', pg.is_visible('#skipModal'))
    pg.click('#skipModal [data-action="closeModal"]')
    check('“Keep it” leaves the question alone', q() == q1 and pg.is_hidden('#skipModal'))
    pg.click('#c-skip'); pg.click('#skipYes')
    q1b = q()
    check('skip gives round 1 a new Family question that wasn’t in this game', q1b != q1 and q1b in QS and q1b not in game0, q1b)
    check('still round 1', 'ROUND 1' in pg.text_content('#rnum'))
    check('skip resets strikes', pg.eval_on_selector_all('#strikes .x.on', 'e => e.length') == 0)
    g = walk()
    check('game still has 5 different questions; only round 1 changed', len(set(g)) == 5 and g[1:] == game0[1:] and g[0] == q1b, g)
    seen = state()['seen']['family-v2']
    check('skipped question goes back into the library; new one is marked dealt', qid(q1) not in seen and qid(q1b) in seen)

    # ---------- blocked while the round has answers ----------
    pg.click('#answers [data-i="0"]')
    check('skip disabled once the round has an answer', not pg.is_enabled('#c-skip'))
    pg.click('#c-undo')
    check('skip enabled again after undo', pg.is_enabled('#c-skip'))

    # ---------- double round keeps ×2 ----------
    for _ in range(2): pg.click('#c-next')
    q3 = q()
    pg.click('#c-skip'); pg.click('#skipYes')
    q3b = q()
    base = int(pg.text_content('#answers [data-i="0"] .pmul').split('×')[0])
    check('round 3 stays a DOUBLE round after a skip', 'DOUBLE' in pg.text_content('#badge') and q3b != q3)
    before = sum(sc()); pg.click('#answers [data-i="0"]')
    check('new round 3 question scores ×2', sum(sc()) - before == base * 2, (base, sum(sc()) - before))
    want = BYQ[q3b]['a'][0]
    check('new question shows its own 5 answers', want[0] in pg.text_content('#answers [data-i="0"]') and base == want[1] and pg.eval_on_selector_all('#answers .ans', 'e => e.length') == 5)

    # ---------- persistence ----------
    pg.reload()
    g = walk()
    check('skip survives reload', q() == q3b and len(set(g)) == 5 and g[0] == q1b and g[2] == q3b)

    # ---------- final round: the library still has questions to swap in ----------
    for _ in range(2): pg.click('#c-next')
    check('final round reached (FINAL + DOUBLE)', 'FINAL' in pg.text_content('#badge') and 'DOUBLE' in pg.text_content('#badge'))
    q5 = q(); pg.click('#c-skip'); pg.click('#skipYes')
    check('skip works on the final round and keeps FINAL + DOUBLE', q() != q5 and q() in QS and 'FINAL' in pg.text_content('#badge') and 'DOUBLE' in pg.text_content('#badge'))
    check('no JS errors (offline)', not errs, errs)

    # ---------- live: players get the new question, face-off restarts ----------
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    env = dict(os.environ, PORT=str(port), HOST='127.0.0.1'); env.pop('HOST_PIN', None)
    proc = subprocess.Popen(['node', str(ROOT / 'server.mjs')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base_url = f'http://127.0.0.1:{port}'
    try:
        for _ in range(100):
            try: urllib.request.urlopen(base_url + '/healthz', timeout=0.5); break
            except Exception: time.sleep(0.05)
        H = b.new_context(viewport={'width': 390, 'height': 844}).new_page()
        H.goto(base_url + '/host'); H.evaluate('localStorage.clear()'); H.reload()
        H.wait_for_function("document.querySelector('#mpLive').classList.contains('on')")
        P = []
        for n in ['SuPar', 'Raj']:
            x = b.new_context(viewport={'width': 390, 'height': 844}).new_page()
            x.goto(base_url + '/'); x.fill('#jname', n); x.click('#jbtn'); x.wait_for_selector('#gameView:not([hidden])'); P.append(x)
        H.wait_for_timeout(700); H.click('#dockInner [data-action="startGame"]')
        if H.is_visible('#startModal'): H.click('#startYes')
        H.wait_for_timeout(700); H.click('#dockInner [data-action="faceGo"]')
        qa = H.text_content('#question')
        P[0].wait_for_function(f"document.querySelector('#question').textContent === {json.dumps(qa)}")
        check('live: players see the question after BUZZER ON', P[0].text_content('#question') == qa)
        H.click('#c-skip'); H.click('#skipYes')
        qb = H.text_content('#question')
        P[0].wait_for_function("document.querySelector('#question').classList.contains('q-hidden')")
        check('live: after a skip, the face-off restarts and players can’t see either question', qa not in P[0].content() and qb not in P[0].content())
        check('live: host face-off card is back', 'FACE-OFF' in H.text_content('#mpBuzz') and H.is_visible('#dockInner [data-action="faceGo"]'))
        H.wait_for_timeout(700); H.click('#dockInner [data-action="faceGo"]')
        P[1].wait_for_function(f"document.querySelector('#question').textContent === {json.dumps(qb)}")
        check('live: BUZZER ON shows the new question to players', all(x.text_content('#question') == qb for x in P))
    finally:
        proc.kill()
    check('no JS errors', not errs, errs)
    b.close()

print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
