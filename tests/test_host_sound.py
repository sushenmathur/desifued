"""Host-phone sound effects (offline host page).

Chromium runs with autoplay locked until a tap (like iOS) and every oscillator is recorded. Checks:
a correct answer dings, a strike buzzes; the first tap switches the audio session to 'playback' (so
sounds play with the iPhone silent switch on); after iOS marks audio 'interrupted' (phone slept) the
next tap resumes it and the sound still plays; the 🔊/🔇 button mutes and unmutes.
"""
from playwright.sync_api import sync_playwright
import os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = os.environ.get('DESI_FEUD_URL') or (ROOT / 'desi-feud.html').as_uri()
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra != '' else ''))
    if not cond: fails.append(name)

INIT = """
(() => {
  window.__osc = []; window.__resumes = 0;
  const start = OscillatorNode.prototype.start;
  OscillatorNode.prototype.start = function (...a) { window.__osc.push(this.type); return start.apply(this, a); };
  const resume = AudioContext.prototype.resume;
  AudioContext.prototype.resume = function () { window.__resumes++; return resume.call(this); };
  const C = window.AudioContext;
  window.AudioContext = function (...a) { const c = new C(...a); window.__ctx = c; return c; };
  window.AudioContext.prototype = C.prototype;
  if (!navigator.audioSession) Object.defineProperty(navigator, 'audioSession', { value: { type: 'auto' }, configurable: true });
})();
"""
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=user-gesture-required'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
    ctx.add_init_script(INIT)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.evaluate('localStorage.clear()'); pg.reload()
    osc = lambda: pg.evaluate('window.__osc.slice()')
    def after(fn, wait=600):
        n = len(osc()); fn(); pg.wait_for_timeout(wait); return osc()[n:]
    def dock(a): pg.wait_for_timeout(700); pg.tap(f'#dockInner [data-action="{a}"]')

    new = after(lambda: pg.tap('#answers [data-i="0"]'))
    check('correct answer → ding on the host phone', new.count('triangle') == 2, new)
    check('audio is running after the first tap', pg.evaluate('window.__ctx && window.__ctx.state') == 'running')
    check('first tap sets audio session to “playback” (plays with the silent switch on)', pg.evaluate('navigator.audioSession.type') == 'playback')
    new = after(lambda: dock('strike'))
    check('strike → buzzer on the host phone', 'sawtooth' in new, new)

    # iOS marks audio 'interrupted' after the phone sleeps: the next tap must resume it
    pg.evaluate("""() => { const c = window.__ctx; window.__fake = 'interrupted';
        Object.defineProperty(c, 'state', { configurable: true, get() { return window.__fake || Object.getOwnPropertyDescriptor(BaseAudioContext.prototype, 'state').get.call(c); } });
        c.suspend(); }""")
    r0 = pg.evaluate('window.__resumes')
    pg.evaluate("() => { const c = window.__ctx; const res = c.resume.bind(c); c.resume = () => { window.__fake = null; window.__resumes++; return res(); }; }")
    new = after(lambda: pg.tap('#answers [data-i="1"]'))
    check('after an iOS “interrupted” state, the next tap resumes audio', pg.evaluate('window.__resumes') > r0 and pg.evaluate('window.__ctx.state') == 'running')
    check('…and the correct-answer ding still plays', new.count('triangle') >= 2, new)

    # mute / unmute
    pg.tap('#soundBtn')
    new = after(lambda: pg.tap('#answers [data-i="2"]'))
    check('🔇 muted → no sound', new == [], new)
    new = after(lambda: pg.tap('#soundBtn'))
    check('🔊 back on → confirmation ding', new.count('triangle') >= 2, new)
    new = after(lambda: dock('strike'))
    check('…and strikes buzz again', 'sawtooth' in new, new)
    check('no JS errors', not errs, errs)
    b.close()

print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
