"""Question dealing (offline host): 5-round games from the question library.

First game in the default Family category = family-v2 questions 1–5 in order. Rounds 3 and 5 are
double (×2 applied to whatever question lands there) and round 5 is the final. RESTART / PLAY AGAIN
deal 5 new questions from the category: none from the previous game, and no repeats until all 30 of the
category's questions have been used (6 games). Dealt questions survive a reload; old saves don't load.
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = os.environ.get('DESI_FEUD_URL') or (ROOT / 'desi-feud.html').as_uri()
LIB = json.loads((ROOT / 'tests' / 'fixtures' / 'desi-feud-library-top5.json').read_text(encoding='utf-8'))
PACK = {p['id']: p for p in LIB['packs']}
FAM_FIRST = [r['q'] for r in PACK['family-v2']['rounds'][:5]]
FAM_ALL = {r['q'] for s in ('family-v2', 'family-2') for r in PACK[s]['rounds']}
BYQ = {r['q']: r for p in LIB['packs'] for r in p['rounds']}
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
    q = lambda: pg.text_content('#question')

    def walk():
        """The 5 rounds of the current game: (question, badge, first answer points text). Ends on round 1."""
        for _ in range(5):
            if pg.is_enabled('#c-prev'): pg.click('#c-prev')
        out = []
        for r in range(5):
            badge = '' if pg.is_hidden('#badge') else pg.text_content('#badge')
            out.append((q(), badge, pg.text_content('#answers [data-i="0"] .apts'), pg.eval_on_selector_all('#answers .ans', 'e => e.length')))
            if r < 4: pg.click('#c-next')
        for _ in range(4): pg.click('#c-prev')
        return out

    def check_shape(rounds, label):
        qs = [x[0] for x in rounds]
        check(label + ': 5 different Family questions', len(set(qs)) == 5 and all(x in FAM_ALL for x in qs), qs)
        check(label + ': 5 answers on every question', all(x[3] == 5 for x in rounds))
        doubles = [i + 1 for i, x in enumerate(rounds) if 'DOUBLE' in x[1]]
        finals = [i + 1 for i, x in enumerate(rounds) if 'FINAL' in x[1]]
        check(label + ': double rounds are 3 and 5', doubles == [3, 5], doubles)
        check(label + ': final is round 5 only', finals == [5], finals)
        check(label + ': ×2 shown on rounds 3 and 5 only', all(('× 2' in x[2]) == (i + 1 in (3, 5)) for i, x in enumerate(rounds)))
        return qs

    g1 = check_shape(walk(), 'first game')
    check('first game: family-v2 questions 1–5 in order', g1 == FAM_FIRST, g1)

    # ×2 really applies on round 3
    pg.click('#c-next'); pg.click('#c-next')
    base = BYQ[q()]['a'][0][1]
    tot = lambda: sum(int(pg.text_content(f'#tile-{t} .tscore')) for t in ('masala', 'tadka'))
    pg.click('#answers [data-i="0"]')
    check('round 3 first answer scores ×2', tot() == base * 2, (base, tot()))
    pg.click('#c-undo')

    def restart():
        pg.click('#c-restart'); pg.click('#restartYes'); pg.wait_for_timeout(100)

    games = [g1]
    for n in range(2, 7):
        restart()
        g = check_shape(walk(), f'game {n}')
        check(f'game {n}: no question from game {n - 1}', not set(g) & set(games[-1]))
        games.append(g)
    seen = [x for g in games for x in g]
    check('6 games use all 30 Family questions with no repeats', len(seen) == 30 and set(seen) == FAM_ALL, len(set(seen)))
    restart()
    g7 = check_shape(walk(), 'game 7 (library used up → new cycle)')
    check('game 7: still nothing from game 6', not set(g7) & set(games[-1]))

    pg.reload()
    check('dealt questions survive a reload', [x[0] for x in walk()] == g7)

    # PLAY AGAIN deals new questions too
    while 'FINAL RESULTS' not in pg.text_content('#c-next'): pg.click('#c-next')
    pg.click('#c-next'); pg.click('#final [data-action="playAgain"]')
    g8 = check_shape(walk(), 'after PLAY AGAIN')
    check('PLAY AGAIN: nothing from the previous game', not set(g8) & set(g7))

    # Older saves (7-answer / 15-round, v8 and below) are not loaded: a fresh game starts instead
    st = json.loads(pg.evaluate("localStorage.getItem('desi-feud-v1')"))
    st['v'] = 8; st['r'] = 2
    pg.evaluate("s => localStorage.setItem('desi-feud-v1', s)", json.dumps(st)); pg.reload()
    check('v8 save not loaded: fresh game on round 1', 'ROUND 1' in pg.text_content('#rnum') and pg.eval_on_selector_all('#answers .ans', 'e => e.length') == 5)
    check('no JS errors', not errs, errs)
    b.close()

print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
