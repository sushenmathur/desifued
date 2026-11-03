"""SKIP QUESTION (host): swap the current round's question with a random unplayed round.

Offline: the skip confirms first, gives round N a different question from the same pack, sends the
skipped question to a later round (nothing lost or repeated), resets strikes, keeps the round's
double/final status, is blocked while the round has answers (works again after undo), persists across
reload. Live: players see the new question, and the face-off restarts with the question hidden.
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib, socket, subprocess, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = os.environ.get('DESI_FEUD_URL') or (ROOT / 'desi-feud.html').as_uri()
FAM = json.loads((ROOT / 'tests' / 'fixtures' / 'desi-feud-family-v2.json').read_text(encoding='utf-8'))['rounds']
QS = [r['q'] for r in FAM]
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
    state = lambda: json.loads(pg.evaluate("localStorage.getItem('desi-feud-v1')"))
    q = lambda: pg.text_content('#question')
    sc = lambda: (int(pg.text_content('#tile-masala .tscore')), int(pg.text_content('#tile-tadka .tscore')))
    def dock(a): pg.wait_for_timeout(700); pg.click(f'#dockInner [data-action="{a}"]')
    def walk():
        """All 15 questions in round order, then return to where we were."""
        r0 = state()['r']
        for _ in range(15):
            if pg.is_enabled('#c-prev'): pg.click('#c-prev')
        out = []
        for r in range(15):
            out.append(q())
            if r < 14: pg.click('#c-next')
        for _ in range(14 - r0): pg.click('#c-prev')
        return out

    # ---------- round 1 ----------
    check('skip button shown and enabled on a fresh round', pg.is_visible('#c-skip') and pg.is_enabled('#c-skip'))
    dock('strike')
    q1 = q()
    pg.click('#c-skip')
    check('skip asks to confirm', pg.is_visible('#skipModal'))
    pg.click('#skipModal [data-action="closeModal"]')
    check('“Keep it” leaves the question alone', q() == q1 and pg.is_hidden('#skipModal'))
    pg.click('#c-skip'); pg.click('#skipYes')
    q1b = q()
    check('skip gives round 1 a different question from the same pack', q1b != q1 and q1b in QS, q1b)
    check('still round 1', 'ROUND 1' in pg.text_content('#rnum'))
    check('skip resets strikes', pg.eval_on_selector_all('#strikes .x.on', 'e => e.length') == 0)
    order = walk()
    check('all 15 questions still in the game, none repeated', sorted(order) == sorted(QS))
    k = order.index(q1)
    check('skipped question moved to a later round', k > 0, k + 1)

    # ---------- blocked while the round has answers ----------
    pg.click('#answers [data-i="0"]')
    check('skip disabled once the round has an answer', not pg.is_enabled('#c-skip'))
    pg.click('#c-undo')
    check('skip enabled again after undo', pg.is_enabled('#c-skip'))

    # ---------- double round keeps ×2 ----------
    for _ in range(3): pg.click('#c-next')
    q4 = q()
    pg.click('#c-skip'); pg.click('#skipYes')
    q4b = q()
    base = int(pg.text_content('#answers [data-i="0"] .pmul').split('×')[0])
    check('round 4 stays a DOUBLE round after a skip', 'DOUBLE' in pg.text_content('#badge') and q4b != q4)
    before = sum(sc()); pg.click('#answers [data-i="0"]')
    check('new round 4 question scores ×2', sum(sc()) - before == base * 2, (base, sum(sc()) - before))
    want = next(r for r in FAM if r['q'] == q4b)['a'][0]
    check('new question shows its own answers', want[0] in pg.text_content('#answers [data-i="0"]') and base == want[1])

    # ---------- persistence ----------
    pg.reload()
    check('skip survives reload', q() == q4b and sorted(walk()) == sorted(QS))

    # ---------- final round: only earlier unplayed rounds left ----------
    for _ in range(11): pg.click('#c-next')
    check('final round reached', 'FINAL' in pg.text_content('#badge'))
    played = {e['r'] for e in state()['ledger']}
    can = any(r not in played and r != 14 for r in range(15))
    check('final round: skip only if an unplayed round is left to swap with', pg.is_enabled('#c-skip') == can, (sorted(played), can))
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
