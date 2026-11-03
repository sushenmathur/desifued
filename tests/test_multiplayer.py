"""Multiplayer contract: host phone + player phones through server.mjs.

Starts `node server.mjs` on a free port, drives one host page and three player pages
(separate browser contexts = separate phones) and checks join/teams, buzzer, hidden
answers, live reveal/undo, strikes (3 and 2), steal, team moves, reload, final screen,
HOST_PIN protection and player-view layout at 320/375/390 px.
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib, socket, subprocess, time, urllib.request, urllib.error

ROOT = pathlib.Path(__file__).resolve().parents[1]
# Expected questions/answers come from the default Family pack (first game = pack order).
LIB = json.loads((ROOT / 'tests' / 'fixtures' / 'desi-feud-library-top5.json').read_text(encoding='utf-8'))
R = next(p for p in LIB['packs'] if p['id'] == 'family-v2')['rounds']   # first game = these, in order
N_ANS = 5
Q1, Q2 = R[0]['q'], R[1]['q']
A0, A1 = R[0]['a'][0][0], R[0]['a'][1][0]
P0, P2 = R[0]['a'][0][1], R[0]['a'][2][1]
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra != '' else ''))
    if not cond: fails.append(name)

def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p

def start_server(env_extra=None):
    port = free_port()
    env = dict(os.environ); env.pop('HOST_PIN', None)
    env.update(PORT=str(port), HOST='127.0.0.1', **(env_extra or {}))
    proc = subprocess.Popen(['node', str(ROOT / 'server.mjs')], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f'http://127.0.0.1:{port}'
    for _ in range(100):
        try:
            urllib.request.urlopen(base + '/healthz', timeout=0.5); return proc, base
        except Exception: time.sleep(0.05)
    proc.kill(); raise SystemExit('server did not start')

def post(base, path, body, headers=None):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), method='POST',
                                 headers={'content-type': 'application/json', **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=3) as r: return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}')

# DESI_FEUD_BASE=https://<name>.onrender.com runs against a deployed server instead of a local one
# (DESI_FEUD_PIN = its HOST_PIN, if set). It plays a full game there, so don't run it mid-party.
REMOTE = os.environ.get('DESI_FEUD_BASE', '').rstrip('/')
PIN = os.environ.get('DESI_FEUD_PIN', '')
proc, BASE = (None, REMOTE) if REMOTE else start_server()
SET_HOST = 'localStorage.clear(); localStorage.setItem("desi-feud-pin", ' + json.dumps(PIN) + ')'
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        errs = []
        def phone(w=390, h=844):
            ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True)
            pg = ctx.new_page()
            pg.on('pageerror', lambda e: errs.append(str(e)))
            return ctx, pg

        hctx, H = phone()
        H.goto(BASE + '/host', timeout=90000); H.evaluate(SET_HOST); H.reload()
        H.wait_for_selector('#mpPanel:not([hidden])', timeout=30000)
        H.wait_for_function("document.querySelector('#mpLive').classList.contains('on')", timeout=30000)
        check('host live panel shown with join URL', H.text_content('#mpUrl').strip() == BASE + '/')
        # ---------- waiting room (host) ----------
        check('host opens in the waiting room', 'WAITING ROOM' in H.text_content('#banner'), H.text_content('#banner')[:60])
        check('host dock big button is START GAME', H.is_visible('#dockInner [data-action="startGame"]'))
        check('host still sees every answer in the waiting room', H.eval_on_selector_all('#answers .ans', 'e=>e.length') == N_ANS and A0 in H.text_content('#answers'))
        check('buzzer not live before start', H.is_hidden('#mpBuzz'))
        H.click('#answers [data-i="0"]')
        check('scoring locked before start', int(H.text_content('#tile-masala .tscore')) == 0 and int(H.text_content('#tile-tadka .tscore')) == 0)

        HOST_SMALL = """() => [...document.querySelectorAll('button, summary')].filter(b => { const r=b.getBoundingClientRect(); const s=getComputedStyle(b); return r.width>0 && s.display!=='none' && (r.height<44 || r.width<44); }).map(b => (b.id||b.className||b.textContent).slice(0,30))"""
        def hsc(): return int(H.text_content('#tile-masala .tscore')), int(H.text_content('#tile-tadka .tscore'))
        def hactive(): return 'masala' if 'active' in H.get_attribute('#tile-masala', 'class') else 'tadka'
        def hdock(a): H.wait_for_timeout(700); H.click(f'#dockInner [data-action="{a}"]')

        # ---------- join ----------
        players = {}
        for name in ['Priya', 'Raj', 'Anu']:
            ctx, pg = phone()
            pg.goto(BASE + '/')
            if name == 'Priya':
                check('landing asks for name', pg.is_visible('#jname') and pg.is_visible('#jbtn') and not pg.is_visible('#gameView'))
                pg.click('#jbtn'); check('empty name rejected', 'enter your name' in pg.text_content('#jerr'))
            pg.fill('#jname', name); pg.click('#jbtn')
            pg.wait_for_selector('#gameView:not([hidden])')
            pg.wait_for_function("document.querySelector('#live').classList.contains('on')")
            players[name] = (ctx, pg)
        def team_of(pg): return 'masala' if 'MASALA' in pg.text_content('#meTeam') else 'tadka'
        teams = {n: team_of(pg) for n, (_, pg) in players.items()}
        check('first two players split across teams', teams['Priya'] != teams['Raj'], teams)
        H.wait_for_function("document.querySelectorAll('#mpPanel .mp-pl').length === 3", timeout=5000)
        check('host sees 3 players', H.eval_on_selector_all('#mpPanel .mp-pl', 'e=>e.length') == 3)
        PR = players['Priya'][1]; RJ = players['Raj'][1]; AN = players['Anu'][1]
        check('player marked as own team on scoreboard', 'mine' in PR.get_attribute('#tile-' + teams['Priya'], 'class'))

        # ---------- waiting room (players) ----------
        PR.wait_for_function("document.querySelectorAll('#lobbyTeams .lobby-team span:not(.none)').length === 3")
        check('player sees waiting room with all 3 names', PR.is_visible('#wait') and all(n in PR.text_content('#lobbyTeams') for n in ['Priya', 'Raj', 'Anu']))
        check('player waiting room says you are in', 'You’re in, Priya' in PR.text_content('#waitMsg'))
        check('no question or tiles before start', not PR.is_visible('#play') and Q1 not in PR.content() and PR.eval_on_selector_all('#tiles .tile', 'e=>e.length') == 0)
        check('no buzzer before start', not PR.is_visible('#bzbtn'))
        H.wait_for_function("document.querySelector('#banner').textContent.includes('Anu')")
        check('host waiting room lists joined players', all(n in H.text_content('#banner') for n in ['Priya', 'Raj', 'Anu']))
        H.set_viewport_size({'width': 320, 'height': 568}); H.wait_for_timeout(200)
        hb = H.evaluate(HOST_SMALL) ; hsw = H.evaluate('document.documentElement.scrollWidth')
        check('host waiting room layout at 320px (no overflow, 44px targets)', not hb and hsw <= 320, (hb, hsw))
        H.set_viewport_size({'width': 390, 'height': 844})
        hdock('startGame')
        H.wait_for_function("!document.querySelector('#banner').textContent.includes('WAITING ROOM')")
        check('START GAME (both teams filled) starts without asking', H.is_hidden('#startModal'))
        check('host face-off panel after start', 'FACE-OFF' in H.text_content('#mpBuzz'))
        check('host dock big button is BUZZER ON', H.is_visible('#dockInner [data-action="faceGo"]'))
        PR.wait_for_selector('#play:not([hidden])')
        check('after START: board shows, question still hidden from players', not PR.is_visible('#wait') and Q1 not in PR.content() and 'buzzer' in PR.text_content('#question'))
        check('host still sees the question (and every answer) before BUZZER ON', H.text_content('#question') == Q1 and A0 in H.text_content('#answers'))
        check('host is told players can’t see the question yet', 'can’t see the question' in H.text_content('#mpBuzz'))

        # ---------- hidden answers ----------
        PR.wait_for_selector('#tiles .tile')
        check('no player has the question before BUZZER ON', all(Q1 not in pg.content() for _, pg in players.values()))
        check(f'player sees {N_ANS} hidden tiles', PR.eval_on_selector_all('#tiles .tile.hid', 'e=>e.length') == N_ANS)
        check('no answer text anywhere in player DOM', A0 not in PR.content() and A1 not in PR.content())
        check('player shows 3 strike slots', PR.eval_on_selector_all('#strikes .x', 'e=>e.length') == 3)

        # ---------- face-off: host nominates one player per team, then switches the buzzer on ----------
        pid = lambda pg: json.loads(pg.evaluate("localStorage.getItem('desi-feud-player')"))['id']
        rid, prid = pid(RJ), pid(PR)
        check('no BUZZ button for anyone before the host switches it on', not any(pg.is_visible('#bzbtn') for _, pg in players.values()))
        H.click(f'#mpBuzz [data-action="facePick"][data-id="{rid}"]')
        H.click(f'#mpBuzz [data-action="facePick"][data-id="{prid}"]')
        check('host picked Raj and Priya', H.get_attribute(f'#mpBuzz [data-id="{rid}"]', 'aria-pressed') == 'true' and H.get_attribute(f'#mpBuzz [data-id="{prid}"]', 'aria-pressed') == 'true')
        RJ.wait_for_selector('#bzface.bzface-me')
        check('nominee sees “you’re in the face-off”', 'in the face-off' in RJ.text_content('#bzface'))
        AN.wait_for_function("document.querySelector('#bzface') && document.querySelector('#bzface').textContent.includes('Raj')")
        check('other players see who faces off (Raj vs Priya), no button', 'Priya' in AN.text_content('#bzface') and not AN.is_visible('#bzbtn'))
        hdock('faceGo')
        RJ.wait_for_selector('#bzbtn', state='visible'); PR.wait_for_selector('#bzbtn', state='visible')
        AN.wait_for_function(f"document.querySelector('#question').textContent === {json.dumps(Q1)}")
        check('BUZZER ON reveals the question to everyone (nominees and the rest)', all(pg.text_content('#question') == Q1 for _, pg in players.values()))
        check('non-nominee sees the question but no BUZZ button', not AN.is_visible('#bzbtn'))
        check('BUZZER ON: only the two nominees get a BUZZ button', RJ.is_visible('#bzbtn') and PR.is_visible('#bzbtn') and not AN.is_visible('#bzbtn'))
        check('host shows buzzer live for Raj vs Priya', 'Buzzer is live' in H.text_content('#mpBuzz') and 'Raj' in H.text_content('#mpBuzz') and 'Priya' in H.text_content('#mpBuzz'))
        RJ.click('#bzbtn')
        H.wait_for_function("document.querySelector('#mpBuzz').textContent.includes('Raj')", timeout=5000)
        check('host: buzz sets playing team to Raj\'s team', hactive() == teams['Raj'], hactive())
        PR.wait_for_selector('#bzres:not([hidden])')
        check('other player sees who buzzed first', 'Raj buzzed first' in PR.text_content('#bzres'), PR.text_content('#bzres'))
        RJ.wait_for_selector('#bzres.mine')
        check('winner sees YOU BUZZED FIRST', 'YOU BUZZED FIRST' in RJ.text_content('#bzres'))
        check('buzzer hidden after the buzz', not PR.is_visible('#bzbtn'))
        st, j = post(BASE, '/api/buzz', {'id': json.loads(AN.evaluate("localStorage.getItem('desi-feud-player')"))['id'], 'buzzId': 'x'})
        check('late buzz rejected', st == 200 and not j.get('first'))
        bt = teams['Raj']

        # ---------- reveal / undo ----------
        H.click('#answers [data-i="0"]')
        PR.wait_for_selector('#tiles [data-i="0"].found')
        check(f'reveal: tile 0 shows {A0} {P0}', A0 in PR.text_content('#tiles [data-i="0"]') and PR.text_content('#tiles [data-i="0"] .tpts') == str(P0))
        check('reveal: player score matches host', int(PR.text_content(f'#tile-{bt} .tscore')) == P0)
        check('still hidden: tile 1 text not on player', A1 not in PR.content())
        check('host buzzer line closed after first answer', 'Re-open' not in H.text_content('#mpBuzz'))
        hdock('undo')
        PR.wait_for_selector('#tiles [data-i="0"].hid')
        check('undo hides tile again on player', A0 not in PR.content())

        # ---------- strikes + steal ----------
        H.click('#answers [data-i="0"]')
        for k in range(3): hdock('strike')
        PR.wait_for_function("document.querySelectorAll('#strikes .x.on').length === 3")
        check('player shows 3 strikes', True)
        check('player THREE STRIKES banner', 'THREE STRIKES' in PR.text_content('#banner'), PR.text_content('#banner'))
        hdock('steal')
        PR.wait_for_function("document.querySelector('#banner').textContent.includes('IS STEALING')")
        check('player steal banner names stealing team', ('TEAM ' + ('TADKA' if bt == 'masala' else 'MASALA')) in PR.text_content('#banner'))
        H.click('#answers [data-i="2"]')  # third answer
        PR.wait_for_function("document.querySelector('#banner').textContent.includes('STOLEN')")
        check(f'player STOLEN banner with {P0 + P2} points', str(P0 + P2) in PR.text_content('#banner'), PR.text_content('#banner'))
        check('round over reveals remaining answers as NOT FOUND', PR.eval_on_selector_all('#tiles .tile.missed', 'e=>e.length') == N_ANS - 2)   # 2 found, rest revealed
        hs = hsc()
        check('player scores equal host scores', (int(PR.text_content('#tile-masala .tscore')), int(PR.text_content('#tile-tadka .tscore'))) == hs, hs)

        # ---------- team move ----------
        rid = json.loads(RJ.evaluate("localStorage.getItem('desi-feud-player')"))['id']
        H.click(f'#mpPanel [data-action="mpMove"][data-id="{rid}"]')
        RJ.wait_for_function(f"!document.querySelector('#meTeam').textContent.includes('{bt.upper()}')", timeout=5000)
        check('host move updates the player\'s team', team_of(RJ) != bt)

        # ---------- next round + 2 strikes setting ----------
        hdock('next')
        PR.wait_for_function("document.querySelector('#rnum').textContent.includes('ROUND 2')")
        check('next round: tiles hidden, question hidden until BUZZER ON', PR.eval_on_selector_all('#tiles .tile.hid', 'e=>e.length') == N_ANS and Q2 not in PR.content())
        H.wait_for_function("document.querySelector('#mpBuzz').textContent.includes('FACE-OFF')")
        check('face-off panel returns on the new round (no buzzer until ON)', H.is_visible('#dockInner [data-action="faceGo"]') and not PR.is_visible('#bzbtn'))
        hdock('faceGo')
        PR.wait_for_function(f"document.querySelector('#question').textContent === {json.dumps(Q2)}")
        check('round 2: question revealed on BUZZER ON', PR.text_content('#question') == Q2)
        H.click('#mpStrikeSet [data-n="2"]')
        PR.wait_for_function("document.querySelectorAll('#strikes .x').length === 2")
        check('2-strike setting reaches players', True)
        check('host shows only 2 strike marks', H.eval_on_selector_all('#strikes .x:not([hidden])', 'e=>e.length') == 2)
        hdock('strike'); hdock('strike')
        H.wait_for_timeout(700)
        check('host: 2 strikes unlocks STEAL', H.is_visible('#dockInner [data-action="steal"]') and 'TWO STRIKES' in H.text_content('#banner'))
        PR.wait_for_function("document.querySelector('#banner').textContent.includes('TWO STRIKES')")
        check('player TWO STRIKES banner', True)
        H.click('#mpStrikeSet [data-n="3"]')
        H.wait_for_timeout(200)
        check('back to 3 strikes resumes play', 'THREE STRIKES' not in H.text_content('#banner') and H.is_visible('#dockInner [data-action="strike"]'))

        # ---------- reload keeps player joined ----------
        AN.reload()
        AN.wait_for_selector('#gameView:not([hidden])')
        AN.wait_for_function("document.querySelector('#rnum') && document.querySelector('#rnum').textContent.includes('ROUND 2')")
        check('player reload stays joined and in sync', 'Anu' in AN.text_content('#meName'))

        # ---------- re-open buzzer (same two nominees) ----------
        H.click('#c-reset')
        want = len({team_of(pg) for _, pg in players.values()})   # one nominee per team that has players
        for _ in range(50):   # a player who just reloaded may still be reconnecting
            up = [(n, pg) for n, (_, pg) in players.items() if pg.is_visible('#bzbtn')]
            if len(up) == want: break
            H.wait_for_timeout(100)
        check(f'round 2: one BUZZ button per team with players ({want})', len(up) == want, [n for n, _ in up])
        n0, pg0 = up[0]
        pg0.click('#bzbtn')
        H.wait_for_function(f"document.querySelector('#mpBuzz').textContent.includes('{n0}')")
        H.click('#mpBuzz [data-action="reopenBuzz"]')
        pg0.wait_for_selector('#bzbtn', state='visible')
        check('host can re-open the buzzer for the same nominees', all(pg.is_visible('#bzbtn') for _, pg in up))

        # ---------- kick ----------
        aid = json.loads(AN.evaluate("localStorage.getItem('desi-feud-player')"))['id']
        H.click(f'#mpPanel [data-action="mpKick"][data-id="{aid}"]')
        AN.wait_for_selector('#joinView:not([hidden])', timeout=5000)
        check('removed player returns to landing', 'removed you' in AN.text_content('#jerr'))

        # ---------- final ----------
        while 'FINAL RESULTS' not in H.text_content('#c-next'): H.click('#c-next')
        H.wait_for_timeout(300)
        H.click('#c-next')
        PR.wait_for_selector('#final:not([hidden])', timeout=5000)
        check('player final screen winner matches host', PR.text_content('#winner') == H.text_content('#winner'), (PR.text_content('#winner'), H.text_content('#winner')))
        check('player final has personal line', len(PR.text_content('#yours')) > 0)
        hctx.close()
        for ctx, _ in players.values(): ctx.close()

        # ---------- player layout ----------
        JS_SMALL = """() => [...document.querySelectorAll('button, input')].filter(b => { const r=b.getBoundingClientRect(); const s=getComputedStyle(b); return r.width>0 && s.display!=='none' && s.visibility!=='hidden' && (r.height<44 || r.width<44); }).map(b => (b.id||b.className||b.textContent).slice(0,30) + ' ' + Math.round(b.getBoundingClientRect().width)+'x'+Math.round(b.getBoundingClientRect().height))"""
        shots = os.environ.get('DESI_FEUD_SHOTS', '/tmp')
        hctx, H = phone(); H.goto(BASE + '/host', timeout=90000); H.evaluate(SET_HOST); H.reload()
        H.wait_for_function("document.querySelector('#mpLive').classList.contains('on')")
        H.wait_for_timeout(500)
        while H.query_selector('#mpPanel [data-action="mpKick"]'):  # clear players left over from the game above
            n = H.eval_on_selector_all('#mpPanel [data-action="mpKick"]', 'e=>e.length')
            H.click('#mpPanel [data-action="mpKick"]')
            H.wait_for_function(f"document.querySelectorAll('#mpPanel [data-action=mpKick]').length < {n}")
        for w, h in [(320, 568), (375, 667), (390, 844)]:
            ctx, pg = phone(w, h)
            pg.goto(BASE + '/')
            bad = []
            def lay(label):
                sw = pg.evaluate('document.documentElement.scrollWidth')
                if sw > w: bad.append((label, 'overflow', sw))
                bad.extend((label, t) for t in pg.evaluate(JS_SMALL))
                pg.screenshot(path=f'{shots}/p_{w}_{label}.png')
            lay('join')
            pg.fill('#jname', f'P{w}'); pg.click('#jbtn'); pg.wait_for_selector('#gameView:not([hidden])')
            if w == 320:
                pg.wait_for_selector('#lobbyTeams .lobby-team span:not(.none)'); pg.wait_for_timeout(300)
                lay('lobby')
                H.wait_for_timeout(700); H.click('#dockInner [data-action="startGame"]')
                H.wait_for_selector('#startModal:not([hidden])')
                check('START with an empty team asks to confirm', 'has no players yet' in H.text_content('#startSub'), H.text_content('#startSub'))
                H.click('#startYes')
            pg.wait_for_selector('#tiles .tile'); pg.wait_for_timeout(300)
            lay('buzz')
            H.click('#answers [data-i="1"]'); pg.wait_for_selector('#tiles [data-i="1"].found'); pg.wait_for_timeout(700)
            lay('reveal')
            if w == 320: check('host skips the face-off (taps an answer): players get the question', not pg.eval_on_selector('#question', 'e => e.classList.contains("q-hidden")') and len(pg.text_content('#question')) > 10)
            H.wait_for_timeout(700); H.click('#dockInner [data-action="undo"]')  # reset for the next width
            check(f'player layout {w}px', not bad, bad)
            ctx.close()

        # ---------- festive landing + rules pop-up ----------
        ctx, pg = phone(320, 568)
        ext = []
        pg.on('request', lambda r: ext.append(r.url) if not r.url.startswith((BASE, 'data:')) else None)
        pg.goto(BASE + '/'); pg.wait_for_timeout(600)
        check('landing: big “Welcome to SUSHEN’S DESI FEUD” heading', ' '.join(pg.text_content('h1.fw-hero').split()).startswith('Welcome to SUSHEN’S DESI FEUD'))
        check('landing: name placeholder is “e.g. SuPar”', pg.get_attribute('#jname', 'placeholder') == 'e.g. SuPar')
        px = pg.evaluate("() => { const c=document.querySelector('#fw'); const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let n=0; for (let i=3;i<d.length;i+=4) if (d[i]>0) n++; return n; }")
        check('landing: fireworks are drawing', pg.is_visible('#fw') and px > 0, px)
        # Family Feud-style redesign (DESIGN.md)
        check('landing: DESI / FEUD on a blue oval with SUSHEN’S inside it', pg.is_visible('.lp-oval .fw-owner') and pg.eval_on_selector_all('.lp-oval .lp-w', 'e => e.map(w => w.textContent)') == ['DESI', 'FEUD'])
        check('landing: big first letters D and F', pg.eval_on_selector_all('.lp-cap', 'e => e.map(x => x.textContent)') == ['D', 'F'])
        check('landing: MASALA vs TADKA strip', pg.is_visible('.lp-vs') and 'MASALA' in pg.text_content('.lp-vs') and 'TADKA' in pg.text_content('.lp-vs'))
        pg.wait_for_function("document.querySelector('#lpTag').textContent === 'Survey Says… Let the games begin!'", timeout=5000)
        check('landing: tagline types itself out in full', True)
        pg.fill('#jname', 'SuPar'); pg.dispatch_event('#jname', 'input')
        check('landing: JOIN label personalises (JOIN AS SUPAR ▶)', pg.text_content('#jbtn') == 'JOIN AS SUPAR ▶', pg.text_content('#jbtn'))
        pg.fill('#jname', ''); pg.dispatch_event('#jname', 'input')
        check('landing: label resets when the name is cleared', pg.text_content('#jbtn') == 'JOIN TEAM ▶')
        pg.click('#lpDiya'); pg.wait_for_timeout(200)
        check('landing: diya easter egg flickers', 'lit' in pg.get_attribute('#lpDiya', 'class'))
        check('landing: JOIN visible without scrolling at 320 × 568', pg.evaluate("() => document.querySelector('#jbtn').getBoundingClientRect().bottom <= innerHeight"))
        pg.click('#joinView [data-rules="open"]')
        check('rules pop-up opens from the landing page', pg.is_visible('#rules') and 'How to play' in pg.text_content('#rlTitle'))
        check('rules explain the face-off nominees', 'nominate one player' in pg.text_content('#rules'))
        rt = pg.text_content('#rules')
        check('rules match the 5-round, 5-answer format', all(x in rt for x in ['Five answers', 'all five answers', 'Rounds 3 and 5 are worth double', 'Each game is 5 rounds', 'Round 5 is the double-points final']) and not any(x in rt for x in ['Seven', 'seven', 'Round 15', '4, 8 and 12']))
        rb = [t for t in pg.evaluate(JS_SMALL)]
        check('rules pop-up at 320 px: 44 px targets, no overflow', not rb and pg.evaluate('document.documentElement.scrollWidth') <= 320, rb)
        # iPhone regression: Safari's visible area is shorter than 100vh (address bar + toolbar). Imitate a
        # 120 px toolbar: the sheet's top must stay on screen and the sheet must scroll to its last line.
        pg.evaluate("document.querySelector('#rules').style.bottom = '120px'"); pg.wait_for_timeout(450)  # let the 0.22 s slide-up finish
        geo = pg.evaluate("""() => { const m = document.querySelector('#rules').getBoundingClientRect(), sh = document.querySelector('.rl-sheet'), r = sh.getBoundingClientRect();
            return { mTop: m.top, mBottom: m.bottom, top: r.top, bottom: r.bottom, scrollable: sh.scrollHeight > sh.clientHeight }; }""")
        check('rules (iPhone toolbar): title stays on screen, sheet fits the visible area', geo['top'] >= geo['mTop'] and geo['bottom'] <= geo['mBottom'] and pg.is_visible('#rlTitle'), geo)
        pg.evaluate("document.querySelector('.rl-sheet').scrollTo(0, 1e6)"); pg.wait_for_timeout(100)
        ok = pg.evaluate("() => { const b = document.querySelector('#rules .rl-ok').getBoundingClientRect(), m = document.querySelector('#rules').getBoundingClientRect(); return b.bottom <= m.bottom + 1 && b.top >= m.top; }")
        check('rules (iPhone toolbar): sheet scrolls down to “Got it!”', geo['scrollable'] and ok)
        pg.evaluate("document.querySelector('#rules').style.bottom = ''")
        pg.keyboard.press('Escape'); check('rules close with Escape', pg.is_hidden('#rules'))
        pg.fill('#jname', 'SuPar'); pg.click('#jbtn'); pg.wait_for_selector('#gameView:not([hidden])')
        check('fireworks stop once the player joins', pg.is_hidden('#fw'))
        check('player page loads nothing from outside the game server (no web fonts/images/CDN)', not ext, ext)
        pg.click('#gameView [data-rules="open"]')
        check('rules link in the game view; strikes follow the host setting (3)', pg.is_visible('#rules') and pg.text_content('#rlStrikes') == 'Three strikes')
        pg.click('#rules .rl-ok'); check('rules close with “Got it!”', pg.is_hidden('#rules'))
        # bug: after Leave, the empty name box showed a stale “JOIN AS SUPAR ▶”
        pg.click('#leaveBtn'); pg.wait_for_selector('#joinView:not([hidden])')
        check('leave: name box empty and JOIN label reset (no stale “JOIN AS SUPAR”)', pg.input_value('#jname') == '' and pg.text_content('#jbtn') == 'JOIN TEAM ▶', (pg.input_value('#jname'), pg.text_content('#jbtn')))
        pg.reload(); pg.wait_for_selector('#joinView:not([hidden])')
        check('leave + reload: still a blank form with “JOIN TEAM ▶”', pg.input_value('#jname') == '' and pg.text_content('#jbtn') == 'JOIN TEAM ▶', (pg.input_value('#jname'), pg.text_content('#jbtn')))
        ctx.close()
        rctx = b.new_context(viewport={'width': 320, 'height': 568}, reduced_motion='reduce'); rp = rctx.new_page()
        rp.goto(BASE + '/'); rp.wait_for_timeout(250)
        op = rp.evaluate("() => ['.lp-oval', '.lp-team', '#joinForm', '#jbtn'].map(q => getComputedStyle(document.querySelector(q)).opacity)")
        check('reduced motion: oval, teams and join card fully visible at once', all(float(o) == 1 for o in op) and rp.text_content('#lpTag') == 'Survey Says… Let the games begin!', op)
        rctx.close()
        hctx.close()
        check('no JS errors on host or players', not errs, errs)
        b.close()

    # ---------- HOST_PIN ----------
    if REMOTE:
        st, _ = post(BASE, '/api/kick', {'id': 'nobody'})
        check('deployed: host endpoints ' + ('protected by HOST_PIN' if PIN else 'open, no HOST_PIN set'), (st == 401) == bool(PIN), st)
    else:
        proc2, B2 = start_server({'HOST_PIN': '4321'})
        try:
            view = {'gid': 'g', 'seq': 1, 'tiles': [], 'buzz': {'id': 'g:0.0', 'open': True}}
            st, _ = post(B2, '/api/state', view)
            check('HOST_PIN: state without pin rejected (401)', st == 401, st)
            st, _ = post(B2, '/api/state', view, {'x-host-pin': '0000'})
            check('HOST_PIN: wrong pin rejected', st == 401, st)
            st, _ = post(B2, '/api/state', view, {'x-host-pin': '4321'})
            check('HOST_PIN: correct pin accepted', st == 200, st)
            st, j = post(B2, '/api/join', {'name': '<b>Hacker</b>'})
            check('player names sanitised', st == 200 and '<' not in j['name'], j)
            st, _ = post(B2, '/api/kick', {'id': j['id']})
            check('HOST_PIN: kick without pin rejected', st == 401, st)
            _, a = post(B2, '/api/join', {'name': 'SuPar'}); _, c = post(B2, '/api/join', {'name': 'Bystander'})
            post(B2, '/api/state', {'gid': 'g', 'seq': 2, 'tiles': [], 'buzz': {'id': 'g:0.1', 'open': True, 'allowed': [a['id']]}}, {'x-host-pin': '4321'})
            st, _ = post(B2, '/api/buzz', {'id': c['id'], 'buzzId': 'g:0.1'})
            check('server: non-nominated player cannot buzz (403)', st == 403, st)
            st, r = post(B2, '/api/buzz', {'id': a['id'], 'buzzId': 'g:0.1'})
            check('server: nominated player buzzes first', st == 200 and r.get('first'), r)
        finally:
            proc2.kill()
finally:
    if proc: proc.kill()

print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
