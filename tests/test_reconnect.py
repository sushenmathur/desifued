"""Players' phones and the host's phone reconnect by themselves (no lock/unlock or reload needed).

A 502 from the tunnel (which ends an EventSource for good), a server restart, and a connection that dies
silently (no ping for 50 s) must all recover, with the player keeping their name and team. A player who
left, or was removed, must not be reconnected. The host must get new players and buzzes again, and resend a
tap that failed to reach the server.
"""
from playwright.sync_api import sync_playwright
import http.client, json, os, pathlib, socket, subprocess, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra != '' else ''))
    if not cond: fails.append(name)
s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
BASE = f'http://127.0.0.1:{port}'
def serve():
    env = dict(os.environ, PORT=str(port), HOST='127.0.0.1'); env.pop('HOST_PIN', None)
    pr = subprocess.Popen(['node', str(ROOT / 'server.mjs')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try: urllib.request.urlopen(BASE + '/healthz', timeout=0.5); return pr
        except Exception: time.sleep(0.05)
    pr.kill(); raise SystemExit('server did not start')
SPY = "window.__es = []; const E = EventSource; window.EventSource = class extends E { constructor(u) { super(u); __es.push(this); } };"
LIVE = "document.querySelector('#live').classList.contains('on')"
def ok(pg, js, ms=10000):
    try: pg.wait_for_function(js, timeout=ms); return True
    except Exception: return False

proc = serve()
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); errs = []
        H = b.new_context().new_page(); H.goto(BASE + '/host'); H.wait_for_function("document.querySelector('#mpLive').classList.contains('on')")
        def phone(name, clock=False):
            c = b.new_context(viewport={'width': 390, 'height': 844}); c.add_init_script(SPY); pg = c.new_page()
            if clock: pg.clock.install()
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(BASE + '/'); pg.fill('#jname', name); pg.click('#jbtn'); pg.wait_for_function(LIVE); return pg
        def bad_gateway(pg): pg.context.route('**/api/events*', lambda r: r.fulfill(status=502, body='bad gateway'))
        def restart():
            global proc
            proc.kill(); proc.wait(); proc = serve()

        A, B = phone('Priya'), phone('Raj')
        team = A.text_content('#meTeam')
        bad_gateway(A); bad_gateway(B); restart(); A.wait_for_timeout(3500)
        check('502: phone says RECONNECTING meanwhile', 'RECONNECTING' in A.text_content('#live'))
        n = B.evaluate('__es.length'); B.click('#leaveBtn'); B.wait_for_timeout(3000)
        check('a player who left is not reconnected', B.evaluate('__es.length') <= n and B.evaluate('__es.every(e => e.readyState === 2)') and B.is_visible('#joinView'))
        A.context.unroute('**/api/events*')
        check('502: phone reconnects by itself', ok(A, LIVE))
        check('502: back on the host’s list by itself, same name and team', ok(H, "[...document.querySelectorAll('#mpPanel .mp-name')].some(e => e.textContent === 'Priya')") and A.text_content('#meTeam') == team)
        check('only one connection is open', A.evaluate('__es.filter(e => e.readyState !== 2).length') == 1)
        A.evaluate('window.__opens = 0; __es.forEach(e => e.addEventListener("open", () => __opens++))'); restart()
        check('plain server restart: reconnects', ok(A, '__opens > 0 && ' + LIVE))

        C = phone('Anu', clock=True); n = C.evaluate('__es.length')
        C.clock.run_for(40000); check('quiet for 40 s: left alone', C.evaluate('__es.length') == n)
        # stop anything arriving on the open stream, as when a connection dies without an error
        C.evaluate("__es[__es.length - 1].dispatchEvent(new MessageEvent('ping', { data: '1' }))")
        C.clock.run_for(45000); check('a ping keeps the connection', C.evaluate('__es.length') == n)
        C.clock.run_for(15000); check('no ping for 50 s: opens a fresh connection', C.evaluate('__es.length') == n + 1 and ok(C, LIVE))
        n = C.evaluate('__es.length'); H.evaluate("() => [...document.querySelectorAll('#mpPanel .mp-pl')].find(e => e.textContent.includes('Anu')).querySelector('[data-action=mpKick]').click()")
        C.wait_for_selector('#joinView:not([hidden])'); C.clock.run_for(70000)
        check('a removed player is not reconnected', C.evaluate('__es.length') == n)

        # ---------- host's phone ----------
        HLIVE = "document.querySelector('#mpLive').classList.contains('on')"
        hc = b.new_context(viewport={'width': 390, 'height': 844}); hc.add_init_script(SPY); H.context.close()
        H = hc.new_page(); H.on('pageerror', lambda e: errs.append(str(e))); H.clock.install()
        H.goto(BASE + '/host'); H.wait_for_function(HLIVE)
        def hdock(a): H.clock.run_for(800); H.click(f'#dockInner [data-action="{a}"]')
        D = phone('Dev'); H.wait_for_function("document.querySelectorAll('#mpPanel .mp-pl').length === 2")
        hdock('startGame'); H.clock.run_for(100); D.wait_for_selector('#play:not([hidden])')
        q = H.text_content('#question')
        D.evaluate("window.__raw = []; __es[__es.length - 1].addEventListener('state', e => __raw.push(e.data))")
        bad_gateway(H); restart(); H.wait_for_function("__es[__es.length - 1].readyState === 2")
        check('host 502: says RECONNECTING meanwhile', 'RECONNECTING' in H.text_content('#mpLive'))
        H.context.unroute('**/api/events*'); H.clock.run_for(4000)
        check('host 502: reconnects by itself', ok(H, HLIVE + ' && __es[__es.length - 1].readyState === 1'))
        E2 = phone('Meera'); check('host: sees a new player after recovering', ok(H, "document.querySelector('#mpPanel').textContent.includes('Meera')"))
        H.wait_for_function("document.querySelectorAll('#mpPanel .mp-pl').length === 3"); H.clock.run_for(100)
        check('host recovery mid face-off doesn’t leak the question', q not in D.content() and q not in E2.content() and q not in ''.join(D.evaluate('__raw')))
        hdock('faceGo'); H.clock.run_for(100)
        up = next((g for g in (A, D, E2) if ok(g, "document.querySelector('#bzbtn').offsetWidth > 0", 3000)), None)
        if up: up.click('#bzbtn')
        check('host: gets the buzz after recovering', up is not None and ok(H, "document.querySelector('#mpBuzz').textContent.includes('buzzed first')"), H.text_content('#mpBuzz'))
        H.context.route('**/api/state', lambda r: r.fulfill(status=502, body='bad gateway'))
        H.click('#answers [data-i="0"]'); H.clock.run_for(100); H.wait_for_function('!(' + HLIVE + ')'); H.context.unroute('**/api/state')
        H.clock.run_for(4000); check('host: a tap that didn’t reach the server is sent again', ok(D, "document.querySelector('#tiles .found')", 4000) and ok(H, HLIVE))
        n = H.evaluate('__es.length'); H.evaluate("__es[__es.length - 1].dispatchEvent(new MessageEvent('ping', { data: '1' }))")
        H.clock.run_for(45000); check('host: a ping keeps the connection', H.evaluate('__es.length') == n)
        H.clock.run_for(15000); check('host: no ping for 50 s opens a fresh connection', H.evaluate('__es.length') == n + 1 and ok(H, HLIVE))
        check('host: only one connection is open', H.evaluate('__es.filter(e => e.readyState !== 2).length') == 1)
        check('no JS errors', not errs, errs); b.close()

    # the server's ping is a real event (a comment would be invisible to the page)
    rs = []
    for role in ('player', 'host'):
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=25); c.request('GET', '/api/events?role=' + role); rs.append((role, c, c.getresponse()))
    for role, c, r in rs:
        got = False; end = time.time() + 24
        try:
            while time.time() < end and not got: got = r.fp.readline().strip() == b'event: ping'
        except OSError: pass
        check(f'server pings the {role} at least every 20 s', got)
finally:
    proc.kill()
print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
