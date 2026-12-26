"""Player-phone sound effects (live, through server.mjs).

Chromium runs with autoplay locked until a tap (like iOS), and every oscillator a phone starts is
recorded. Checks: a correct answer dings, a strike buzzes, a steal plays the fanfare, a failed steal
plays the fail sound, the final plays the win tune; effects fire once per host action (not again when
someone joins); undo is silent; the sound switch mutes; after a reload the "tap to turn on sound" chip
shows until the player taps.
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib, socket, subprocess, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra != '' else ''))
    if not cond: fails.append(name)

RECORD = """
(() => {
  window.__osc = [];
  const start = OscillatorNode.prototype.start;
  OscillatorNode.prototype.start = function (...a) { window.__osc.push(this.type); return start.apply(this, a); };
})();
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
        b = p.chromium.launch(args=['--autoplay-policy=user-gesture-required'])
        errs = []
        H = b.new_context(viewport={'width': 390, 'height': 844}).new_page()
        H.goto(BASE + '/host'); H.evaluate('localStorage.clear()'); H.reload()
        H.wait_for_function("document.querySelector('#mpLive').classList.contains('on')")
        hdock = lambda a: (H.wait_for_timeout(700), H.click(f'#dockInner [data-action="{a}"]'))

        pctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
        pctx.add_init_script(RECORD)
        P = pctx.new_page(); P.on('pageerror', lambda e: errs.append(str(e)))
        P.goto(BASE + '/'); P.fill('#jname', 'SuPar'); P.tap('#jbtn'); P.wait_for_selector('#gameView:not([hidden])')
        P.wait_for_timeout(400)
        osc = lambda: P.evaluate('window.__osc.slice()')
        DING = ['sine', 'sine', 'triangle']   # the reveal bell (plays as the answer panel flips)
        def after(fn, wait=900):
            n = len(osc()); fn(); P.wait_for_timeout(wait); return osc()[n:]
        state = lambda: P.evaluate("() => { try { return window.__ctxState || null } catch (e) { return null } }")
        check('JOIN tap unlocks sound (no “tap to turn on sound” chip)', P.is_hidden('#sndChip'))

        hdock('startGame')
        if H.is_visible('#startModal'): H.click('#startYes')
        hdock('faceGo'); P.wait_for_timeout(500)

        new = after(lambda: H.click('#answers [data-i="0"]'))
        check('correct answer → ding on the player phone', new == DING, new)
        new = after(lambda: hdock('strike'))
        check('strike → buzzer on the player phone', 'sawtooth' in new, new)
        check('strike → full-screen ❌ flash', 'show' in P.get_attribute('#flash', 'class'))

        # A second player joining re-renders the first phone: no replayed sounds
        n = len(osc())
        Q = b.new_context().new_page(); Q.goto(BASE + '/'); Q.fill('#jname', 'Raj'); Q.click('#jbtn'); Q.wait_for_selector('#gameView:not([hidden])')
        P.wait_for_function("document.querySelector('#mates') && document.querySelector('#mates').textContent.includes('Raj') || true")
        P.wait_for_timeout(900)
        check('someone joining doesn’t replay the strike/ding', osc()[n:] == [], osc()[n:])

        new = after(lambda: (H.wait_for_timeout(700), H.click('#c-undo')))
        check('undo is silent on the player phone', new == [], new)

        # steal → fanfare; undo; steal fail → fail sound
        hdock('strike'); hdock('strike'); hdock('strike'); hdock('steal'); P.wait_for_timeout(500)
        new = after(lambda: H.click('#answers [data-i="2"]'))
        check('steal success → steal fanfare (4 notes)', new.count('triangle') == 4, new)
        H.click('#c-undo'); P.wait_for_timeout(500)
        new = after(lambda: H.click('#c-sfail'))
        check('steal fail → fail sound (2 notes)', new == ['triangle', 'triangle'], new)

        # sound switch
        P.click('#sndBtn')
        check('sound switch shows “Sound off” and is remembered', 'Sound off' in P.text_content('#sndBtn') and P.evaluate("localStorage.getItem('desi-feud-sound')") == 'off')
        H.click('#c-next'); P.wait_for_timeout(300); hdock('faceGo'); P.wait_for_timeout(400)
        new = after(lambda: H.click('#answers [data-i="0"]'))
        check('sound off → no ding', new == [], new)
        P.click('#sndBtn')
        new = after(lambda: H.click('#answers [data-i="1"]'))
        check('sound back on → ding again', new == DING, new)

        # reload: no tap yet → chip; tap the chip → unlocked
        P.reload(); P.wait_for_selector('#gameView:not([hidden])'); P.wait_for_timeout(800)
        check('after a reload (no tap yet) the “tap to turn on sound” chip shows', P.is_visible('#sndChip'))
        P.tap('#sndChip'); P.wait_for_timeout(400)
        check('tapping the chip turns sound on and hides it', P.is_hidden('#sndChip'))
        new = after(lambda: H.click('#answers [data-i="2"]'))
        check('after unlocking, correct answers ding', new == DING, new)

        # final → win tune
        while 'FINAL RESULTS' not in H.text_content('#c-next'): H.click('#c-next')
        new = after(lambda: H.click('#c-next'), 1500)
        check('final results → win tune on the player phone', new.count('triangle') == 6, new)

        # layout: chip + sound button at 320 px
        P.set_viewport_size({'width': 320, 'height': 568})
        small = P.evaluate("() => [...document.querySelectorAll('#sndChip, #sndBtn')].filter(b => { const r=b.getBoundingClientRect(); return r.width>0 && (r.height<44 || r.width<44); }).length")
        check('sound controls are 44 px+ at 320 px', small == 0 and P.evaluate('document.documentElement.scrollWidth') <= 320)
        check('no JS errors on the player phone', not errs, errs)
        b.close()
finally:
    proc.kill()

print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
