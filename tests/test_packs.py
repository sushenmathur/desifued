"""Question packs: Family (default), Kids (6–10) and After Dark 18+.

Picker (in that order) shows on first load, after RESTART GAME and after PLAY AGAIN; the chosen
pack id is stored in state (S.v = 6); each pack's tagline shows in the header; switching packs starts a fresh game; an "18+" tag shows in the header
while After Dark is active; an After Dark double round scores ×2; older saves don't load.
Last part runs live through server.mjs: the player phone shows the 18+ tag and After Dark question.
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib, socket, subprocess, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = os.environ.get('DESI_FEUD_URL') or (ROOT / 'desi-feud.html').as_uri()
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra != '' else ''))
    if not cond: fails.append(name)

LIB = {p['id']: p for p in json.loads((ROOT / 'tests' / 'fixtures' / 'desi-feud-library-top5.json').read_text(encoding='utf-8'))['packs']}
cat_q = lambda *ids: {r['q'] for i in ids for r in LIB[i]['rounds']}   # a category = both of its 15-question sets
FAM, KIDS = LIB['family-v2'], LIB['kids-au']                          # first set of each category (first-game order)
FAM_Q, KIDS_Q = cat_q('family-v2', 'family-2'), cat_q('kids-au', 'kids-au-2')
OLD_ORIGINAL_Q = 'Name something Indians take overseas when travelling.'   # removed set: must never appear
AD_PACK = LIB['after-dark']
AD_Q = cat_q('after-dark', 'after-dark-2')
X_PACK = LIB['after-dark-x']; X_Q = cat_q('after-dark-x')
BYQ = {r['q']: r for p in LIB.values() for r in p['rounds']}

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True).new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.evaluate('localStorage.clear()'); pg.reload()
    state = lambda: json.loads(pg.evaluate("localStorage.getItem('desi-feud-v1')") or 'null')
    pressed = lambda pk: pg.get_attribute(f'#packPick [data-pack="{pk}"]', 'aria-pressed') == 'true'
    sc = lambda: (int(pg.text_content('#tile-masala .tscore')), int(pg.text_content('#tile-tadka .tscore')))

    # ---------- first load ----------
    check('picker shown on first load', pg.is_visible('#packPick'))
    order = pg.eval_on_selector_all('#packPick [data-pack]', 'e => e.map(b => b.dataset.pack)')
    check('picker order: Family, Kids, After Dark 18+, X-Rated 18+', order == ['family-v2', 'kids-au', 'after-dark', 'after-dark-x'], order)
    labels = pg.eval_on_selector_all('#packPick [data-pack] b', 'e => e.map(b => b.textContent.trim())')
    check('picker labels', labels[0].startswith('Family') and labels[1].startswith('Kids') and '6–10' in labels[1] and labels[2].startswith('After Dark') and '18+' in labels[2] and labels[3].startswith('X-Rated') and '18+' in labels[3], labels)
    check('old original set removed from the page', OLD_ORIGINAL_Q not in pg.content() and 'Spices / Masala' not in pg.content())
    check('Family is the default pack', pressed('family-v2') and not pressed('kids-au') and not pressed('after-dark'))
    check('no 18+ tag on Family', pg.is_hidden('#pkTag'))
    check('Family round 1 question', pg.text_content('#question') == FAM['rounds'][0]['q'])
    check('Family tagline in header', pg.text_content('#tagline') == FAM['tagline'])

    # ---------- Kids ----------
    pg.click('#packPick [data-pack="kids-au"]')
    check('Kids chosen: stored in state, fresh game', state()['pack'] == 'kids-au' and sc() == (0, 0))
    check('Kids round 1 question (pack order on first game)', pg.text_content('#question') == KIDS['rounds'][0]['q'])
    check('Kids tagline in header', pg.text_content('#tagline') == KIDS['tagline'])
    check('no 18+ tag on Kids', pg.is_hidden('#pkTag'))
    pg.click('#c-restart'); pg.click('#restartYes')
    check('RESTART keeps Kids preselected', pressed('kids-au') and pg.text_content('#question') in KIDS_Q)
    pg.click('#packPick [data-pack="family-v2"]')
    check('back to Family', state()['pack'] == 'family-v2' and pg.text_content('#question') in FAM_Q)

    # ---------- choose After Dark ----------
    pg.click('#answers [data-i="0"]'); pg.click('#c-undo')   # play a little first: still round 1, ledger empty again
    pg.click('#packPick [data-pack="after-dark"]') if pg.is_visible('#packPick') else None
    check('picker hidden once the game has started (first answer)', pg.is_hidden('#packPick'))
    pg.click('#c-restart'); pg.click('#restartYes')
    check('picker shown after RESTART GAME', pg.is_visible('#packPick'))
    pg.click('#c-plus'); pg.click('#adjApply')               # put points on the board, then switch pack
    pg.click('#c-undo') ; pg.click('#c-plus'); pg.click('#adjApply')
    check('picker hides after a scoring action', pg.is_hidden('#packPick'))
    pg.click('#c-restart'); pg.click('#restartYes')
    pg.click('#packPick [data-pack="after-dark"]')
    st = state()
    check('After Dark chosen: pack id stored in state', st and st['pack'] == 'after-dark', st and st.get('pack'))
    check('save version is 11', st and st['v'] == 11, st and st.get('v'))
    check('switching pack starts a fresh game (0–0, round 1, no ledger)', sc() == (0, 0) and 'ROUND 1' in pg.text_content('#rnum') and st['ledger'] == [] and st['r'] == 0)
    check('After Dark question on round 1', pg.text_content('#question') in AD_Q, pg.text_content('#question'))
    check('18+ tag shown in header', pg.is_visible('#pkTag') and pg.text_content('#pkTag') == '18+')
    check('After Dark tagline in header', pg.text_content('#tagline') == AD_PACK['tagline'])
    check('picker closes after choosing', pg.is_hidden('#packPick'))

    # ---------- After Dark double round: first answer ×2 ----------
    for _ in range(2): pg.click('#c-next')
    check('round 3 is a DOUBLE round in After Dark', 'DOUBLE' in pg.text_content('#badge'))
    q4 = pg.text_content('#question')
    rd = BYQ[q4]
    first_text, first_pts = rd['a'][0]
    check('double row shows base × 2 = doubled', pg.text_content('#answers [data-i="0"] .pmul').strip() == f'{first_pts} × 2 =' and pg.text_content('#answers [data-i="0"] .pval') == str(first_pts * 2))
    before = sum(sc()); pg.click('#answers [data-i="0"]')
    check(f'first answer “{first_text}” scores ×2 (+{first_pts * 2})', sum(sc()) - before == first_pts * 2, sc())
    check('answer text is from After Dark', first_text in pg.text_content('#answers [data-i="0"]'))

    # ---------- persistence ----------
    pg.reload()
    check('After Dark survives reload (question, tag, score)', pg.text_content('#question') == q4 and pg.is_visible('#pkTag') and sum(sc()) == first_pts * 2)
    check('picker stays hidden mid-game after reload', pg.is_hidden('#packPick'))

    # ---------- final round + PLAY AGAIN ----------
    for _ in range(2): pg.click('#c-next')
    check('round 5 is the FINAL (and double) round in After Dark', 'FINAL' in pg.text_content('#badge') and 'DOUBLE' in pg.text_content('#badge'))
    pg.click('#c-next')
    check('final screen shows', pg.is_visible('#final'))
    pg.click('#final [data-action="playAgain"]')
    check('picker shown after PLAY AGAIN', pg.is_visible('#packPick'))
    check('PLAY AGAIN keeps the current pack preselected', pressed('after-dark') and state()['pack'] == 'after-dark')
    check('PLAY AGAIN: still After Dark questions', pg.text_content('#question') in AD_Q)
    pg.click('#packPick [data-pack="family-v2"]')
    check('back to Family: tag hidden, Family tagline', pg.is_hidden('#pkTag') and pg.text_content('#tagline') == FAM['tagline'])
    check('back to Family: Family question', pg.text_content('#question') in FAM_Q)

    # ---------- X-Rated is its own category ----------
    check('After Dark no longer deals X-rated questions', not (AD_Q & X_Q))
    pg.click('#c-restart'); pg.click('#restartYes')
    pg.click('#packPick [data-pack="after-dark-x"]')
    check('X-Rated chosen: stored in state, fresh game', state()['pack'] == 'after-dark-x' and sc() == (0, 0))
    check('X-Rated first game: its questions 1–5 in order, starting with round 1', pg.text_content('#question') == X_PACK['rounds'][0]['q'], pg.text_content('#question'))
    check('X-Rated: 18+ tag and its own tagline', pg.is_visible('#pkTag') and pg.text_content('#pkTag') == '18+' and pg.text_content('#tagline') == X_PACK['tagline'])
    xs = []
    for g in range(3):
        if g: pg.click('#c-restart'); pg.click('#restartYes')
        for r in range(5):
            xs.append(pg.text_content('#question'))
            if r < 4: pg.click('#c-next')
    check('X-Rated: 3 games deal all 15 questions, none repeated, nothing from other categories', len(xs) == 15 and set(xs) == X_Q, len(set(xs)))
    pg.click('#c-restart'); pg.click('#restartYes')
    check('X-Rated: 4th game starts a new cycle (still X-rated questions)', pg.text_content('#question') in X_Q)
    pg.click('#packPick [data-pack="family-v2"]')

    # ---------- old saves don't load ----------
    st = state(); st['v'] = 8; st['pack'] = 'after-dark'; st['ledger'] = [{'type': 'adjust', 'r': 0, 'team': 'masala', 'pts': 77}]
    pg.evaluate("s => localStorage.setItem('desi-feud-v1', s)", json.dumps(st)); pg.reload()
    check('v8 save (7-answer era) is not loaded (fresh Family game, picker shown)', sc() == (0, 0) and pg.is_visible('#packPick') and pressed('family-v2'))

    # ---------- layout at 320 px with the picker and tag ----------
    pg.set_viewport_size({'width': 320, 'height': 568})
    pg.click('#packPick [data-pack="after-dark"]'); pg.click('#c-restart'); pg.click('#restartYes'); pg.wait_for_timeout(200)
    small = pg.evaluate("""() => [...document.querySelectorAll('#packPick button, .brand button')].filter(b => { const r=b.getBoundingClientRect(); return r.width>0 && (r.height<44 || r.width<44); }).length""")
    sw = pg.evaluate('document.documentElement.scrollWidth')
    check('320 px: picker + 18+ tag fit (no overflow, 44 px targets)', sw <= 320 and small == 0, (sw, small))
    pg.screenshot(path=os.environ.get('DESI_FEUD_SHOTS', '/tmp') + '/pk_320.png')
    check('no JS errors (host)', not errs, errs)

    # ---------- live: players see the 18+ tag ----------
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    env = dict(os.environ, PORT=str(port), HOST='127.0.0.1'); env.pop('HOST_PIN', None)
    proc = subprocess.Popen(['node', str(ROOT / 'server.mjs')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f'http://127.0.0.1:{port}'
    try:
        for _ in range(100):
            try: urllib.request.urlopen(base + '/healthz', timeout=0.5); break
            except Exception: time.sleep(0.05)
        H = b.new_context(viewport={'width': 390, 'height': 844}).new_page()
        H.goto(base + '/host'); H.evaluate('localStorage.clear()'); H.reload()
        H.wait_for_function("document.querySelector('#mpLive').classList.contains('on')")
        check('live: picker shown in the waiting room', H.is_visible('#packPick'))
        H.click('#packPick [data-pack="after-dark"]')
        P = b.new_context(viewport={'width': 320, 'height': 568}).new_page()
        P.goto(base + '/'); P.fill('#jname', 'Priya'); P.click('#jbtn')
        P.wait_for_selector('#pkTag:not([hidden])')
        check('live: player sees 18+ tag in the waiting room', P.text_content('#pkTag') == '18+')
        H.wait_for_timeout(700); H.click('#dockInner [data-action="startGame"]'); H.click('#startYes')
        P.wait_for_selector('#play:not([hidden])')
        check('live: After Dark question hidden until BUZZER ON', not any(q in P.content() for q in AD_Q))
        H.wait_for_timeout(700); H.click('#dockInner [data-action="faceGo"]')
        P.wait_for_function("!document.querySelector('#question').classList.contains('q-hidden')")
        check('live: player gets the After Dark question on BUZZER ON', P.text_content('#question') in AD_Q, P.text_content('#question'))
        check('live: picker hidden once the game is started', H.is_hidden('#packPick'))
    finally:
        proc.kill()
    b.close()

print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
