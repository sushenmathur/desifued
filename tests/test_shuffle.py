"""Question shuffle contract (offline host).

First game keeps the brief's order. RESTART and PLAY AGAIN shuffle all 15 questions;
double rounds stay at 4, 8, 12 (×2 applied to whichever question is there) and the
🏆 final badge stays on round 15. The order survives a reload; older saves (v5 and below) don't load.
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib
URL = os.environ.get('DESI_FEUD_URL') or (pathlib.Path(__file__).resolve().parents[1] / 'desi-feud.html').as_uri()
FAM = json.loads((pathlib.Path(__file__).resolve().parents[1] / 'tests' / 'fixtures' / 'desi-feud-family-v2.json').read_text(encoding='utf-8'))['rounds']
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

    def walk():
        """Visit all 15 rounds from round 1 via ◀ PREVIOUS / NEXT; return [(question, badge, first answer pts text)]."""
        for _ in range(15): pg.click('#c-prev') if pg.is_enabled('#c-prev') else None
        out = []
        for r in range(15):
            badge = '' if pg.is_hidden('#badge') else pg.text_content('#badge')
            out.append((pg.text_content('#question'), badge, pg.text_content('#answers [data-i="0"] .apts')))
            if r < 14: pg.click('#c-next')
        return out

    first = walk()
    qs1 = [q for q, _, _ in first]
    check('first game: Family pack in its own order', qs1 == [r['q'] for r in FAM])

    def restart():
        pg.click('#c-restart'); pg.click('#restartYes'); pg.wait_for_timeout(100)

    def check_shape(rounds, label):
        qs = [q for q, _, _ in rounds]
        check(label + ': all 15 questions present once', sorted(qs) == sorted(qs1))
        doubles = [i + 1 for i, (_, bd, _) in enumerate(rounds) if 'DOUBLE' in bd]
        finals = [i + 1 for i, (_, bd, _) in enumerate(rounds) if 'FINAL' in bd]
        check(label + ': double badges on rounds 4, 8, 12', doubles == [4, 8, 12], doubles)
        check(label + ': final badge on round 15 only', finals == [15], finals)
        check(label + ': ×2 shown on doubles only', all(('× 2' in pts) == (i + 1 in (4, 8, 12)) for i, (_, _, pts) in enumerate(rounds)))
        return qs

    restart()
    check('restart lands on round 1 with 0–0', 'ROUND 1' in pg.text_content('#rnum'))
    qs2 = check_shape(walk(), 'after restart')
    check('after restart: order is shuffled', qs2 != qs1)

    # ×2 really applies to the shuffled question on round 4
    for _ in range(15): pg.click('#c-prev') if pg.is_enabled('#c-prev') else None
    for _ in range(3): pg.click('#c-next')
    base = int(pg.text_content('#answers [data-i="0"] .pmul').split('×')[0])
    pg.click('#answers [data-i="0"]')
    tot = sum(int(pg.text_content(f'#tile-{t} .tscore')) for t in ('masala', 'tadka'))
    check('round 4 double scores ×2 on the shuffled question', tot == base * 2, (base, tot))

    pg.reload()
    check('shuffled order survives reload', pg.text_content('#question') == qs2[3])

    for _ in range(11): pg.click('#c-next')
    pg.click('#c-next')  # final results
    pg.click('#final [data-action="playAgain"]')
    qs3 = check_shape(walk(), 'after play again')
    check('play again reshuffles (differs from previous game)', qs3 != qs2)

    # Older saves (v5 and below) are not loaded since the Family/Kids/After Dark packs (v6): a fresh game starts
    st = json.loads(pg.evaluate("localStorage.getItem('desi-feud-v1')"))
    st['v'] = 5; st['r'] = 5
    pg.evaluate("s => localStorage.setItem('desi-feud-v1', s)", json.dumps(st)); pg.reload()
    check('v5 save not loaded: fresh game in the Family order', pg.text_content('#question') == FAM[0]['q'] and 'ROUND 1' in pg.text_content('#rnum'))
    check('no JS errors', not errs, errs)
    b.close()

print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
