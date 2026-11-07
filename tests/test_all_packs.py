"""Smoke test: every question in the library, played for real.

1. The game's inline LIBRARY equals tests/fixtures/desi-feud-library-top5.json (105 questions, 5 answers each).
2. For each category (Family, Kids, After Dark 18+): play consecutive 5-round games until every one of the
   category's questions has been dealt (30 each for Family, Kids and After Dark; 15 for X-Rated).
   Every round: check the question is from the category and new, the DOUBLE/FINAL
   badge (rounds 3 and 5 double, 5 final), every answer's text and displayed points (×2 on doubles), tap
   all 5 answers, check the score moves by exactly 100 × multiplier and the board clears. Each game's
   final screen must show the right totals (MASALA plays rounds 1, 3, 5 = 500; TADKA rounds 2, 4 = 200).
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib, re, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = os.environ.get('DESI_FEUD_URL') or (ROOT / 'desi-feud.html').as_uri()
LIB = json.loads((ROOT / 'tests' / 'fixtures' / 'desi-feud-library-top5.json').read_text(encoding='utf-8'))
PACK = {p['id']: p for p in LIB['packs']}
CATS = [('family-v2', ['family-v2', 'family-2']), ('kids-au', ['kids-au', 'kids-au-2']), ('after-dark', ['after-dark', 'after-dark-2']), ('after-dark-x', ['after-dark-x'])]
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra != '' else ''))
    if not cond: fails.append(name)

# ---------- 1. inline data == fixture ----------
html = (ROOT / 'desi-feud.html').read_text(encoding='utf-8')
block = re.search(r'const LIBRARY = (\{.*?\n  \});', html, re.S).group(1)
inline = json.loads(subprocess.run(['node', '-e', 'process.stdout.write(JSON.stringify(' + block + '))'], capture_output=True, text=True, check=True).stdout)
for cat, sets in CATS:
    want = [{'id': r['id'], 'q': r['q'], 'a': r['a']} for s in sets for r in PACK[s]['rounds']]
    n = 15 * len(sets)
    check(f'[{cat}] inline data matches the fixture ({n} questions, 5 answers each)', inline[cat]['qs'] == want and len(want) == n and all(len(x['a']) == 5 for x in want))
    check(f'[{cat}] tagline matches the fixture', inline[cat]['tagline'] == PACK[sets[0]]['tagline'])
check('library has exactly the 4 categories, in picker order', list(inline) == [c for c, _ in CATS], list(inline))

# ---------- 2. play every question ----------
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True).new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    sc = lambda: (int(pg.text_content('#tile-masala .tscore')), int(pg.text_content('#tile-tadka .tscore')))

    for cat, sets in CATS:
        BYQ = {r['q']: r for s in sets for r in PACK[s]['rounds']}
        pg.goto(URL); pg.evaluate('localStorage.clear()'); pg.reload()
        if cat != 'family-v2': pg.click(f'#packPick [data-pack="{cat}"]')
        played, bad, finals = [], [], []
        games = 3 * len(sets)                      # 5 questions a game: every question dealt once
        for game in range(games):
            if game: pg.click('#c-restart'); pg.click('#restartYes')
            exp = {'masala': 0, 'tadka': 0}
            for r in range(5):
                m = 2 if r in (2, 4) else 1
                qt = pg.text_content('#question'); rd = BYQ.get(qt)
                if not rd: bad.append((game + 1, r + 1, 'not in category', qt)); break
                if qt in played: bad.append((game + 1, r + 1, 'repeat', qt))
                played.append(qt)
                if game == 0 and qt != PACK[sets[0]]['rounds'][r]['q']: bad.append((1, r + 1, 'first game not in set order'))
                badge = '' if pg.is_hidden('#badge') else pg.text_content('#badge')
                if ('DOUBLE' in badge) != (m == 2) or ('FINAL' in badge) != (r == 4): bad.append((game + 1, r + 1, 'badge', badge))
                if pg.eval_on_selector_all('#answers .ans', 'e => e.length') != 5: bad.append((game + 1, r + 1, 'not 5 rows'))
                for i, (text, pts) in enumerate(rd['a']):
                    row = f'#answers [data-i="{i}"]'
                    if text not in pg.text_content(row + ' .atext'): bad.append((game + 1, r + 1, i, 'text'))
                    if pg.text_content(row + ' .pval') != str(pts * m): bad.append((game + 1, r + 1, i, 'pts', pg.text_content(row + ' .pval')))
                team = 'tadka' if r % 2 else 'masala'
                for i in range(5): pg.click(f'#answers [data-i="{i}"]')
                exp[team] += 100 * m
                if sc() != (exp['masala'], exp['tadka']): bad.append((game + 1, r + 1, 'score', sc(), exp))
                if 'BOARD CLEARED' not in pg.text_content('#banner'): bad.append((game + 1, r + 1, 'not cleared'))
                pg.click('#c-next')
            finals.append(pg.is_visible('#final') and int(pg.text_content('#fs-masala .n')) == 500 and int(pg.text_content('#fs-tadka .n')) == 200 and pg.text_content('#winner') == 'TEAM MASALA WINS!')
            pg.click('#final [data-action="finalBack"]')
        check(f'[{cat}] {games} games: every round’s question, badge, 5 answers, ×2 points, score and board clear', not bad, bad[:5])
        check(f'[{cat}] {games} games dealt all {len(BYQ)} questions, none repeated', len(played) == len(BYQ) == 15 * len(sets) and set(played) == set(BYQ), len(set(played)))
        check(f'[{cat}] every final screen: MASALA 500, TADKA 200, MASALA wins', all(finals), finals)
    check('no JS errors', not errs, errs)
    b.close()

print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
