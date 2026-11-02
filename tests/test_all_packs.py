"""Smoke test: play all 15 rounds of every question pack (Family, Kids, After Dark).

For each pack: pick it on first load (pack order), then on every round check the question,
the DOUBLE/FINAL badge, every answer's text and displayed points (×2 on doubles), tap all 7
answers and check the score moves by exactly 100 × multiplier and the board clears. At the
end the final screen must show the right totals and winner. Expected values come from
tests/fixtures/*.json, the same files the game's inline data was generated from.
"""
from playwright.sync_api import sync_playwright
import json, os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = os.environ.get('DESI_FEUD_URL') or (ROOT / 'desi-feud.html').as_uri()
PACKS = [('family-v2', 'desi-feud-family-v2.json'), ('kids-au', 'desi-feud-kids-au.json'), ('after-dark', 'desi-feud-after-dark.json')]
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra != '' else ''))
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True).new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    sc = lambda: (int(pg.text_content('#tile-masala .tscore')), int(pg.text_content('#tile-tadka .tscore')))

    for pid, fname in PACKS:
        data = json.loads((ROOT / 'tests' / 'fixtures' / fname).read_text(encoding='utf-8'))
        pg.goto(URL); pg.evaluate('localStorage.clear()'); pg.reload()
        if pid != 'family-v2': pg.click(f'#packPick [data-pack="{pid}"]')
        check(f'[{pid}] pack active with its tagline', pg.text_content('#tagline') == data['tagline'])
        bad = []
        exp = {'masala': 0, 'tadka': 0}
        for r, rd in enumerate(data['rounds']):
            m = rd.get('x', 1)
            if pg.text_content('#question') != rd['q']: bad.append((r + 1, 'question', pg.text_content('#question')))
            if f'ROUND {r + 1}' not in pg.text_content('#rnum'): bad.append((r + 1, 'round label'))
            badge = '' if pg.is_hidden('#badge') else pg.text_content('#badge')
            want = 'DOUBLE' if m > 1 else ('FINAL' if rd.get('fin') else '')
            if (want and want not in badge) or (not want and badge): bad.append((r + 1, 'badge', badge))
            for i, (text, pts) in enumerate(rd['a']):
                row = f'#answers [data-i="{i}"]'
                if text not in pg.text_content(row + ' .atext'): bad.append((r + 1, i, 'text', pg.text_content(row + ' .atext')))
                if pg.text_content(row + ' .pval') != str(pts * m): bad.append((r + 1, i, 'pts', pg.text_content(row + ' .pval')))
            team = 'tadka' if r % 2 else 'masala'          # starting team alternates by round
            for i in range(7): pg.click(f'#answers [data-i="{i}"]')
            exp[team] += 100 * m
            if sc() != (exp['masala'], exp['tadka']): bad.append((r + 1, 'score', sc(), exp))
            if 'BOARD CLEARED' not in pg.text_content('#banner'): bad.append((r + 1, 'not cleared'))
            pg.click('#c-next')
        check(f'[{pid}] all 15 rounds: questions, badges, answers, ×2 points and scores', not bad, bad[:5])
        check(f'[{pid}] final screen totals', pg.is_visible('#final') and int(pg.text_content('#fs-masala .n')) == exp['masala'] and int(pg.text_content('#fs-tadka .n')) == exp['tadka'], exp)
        w = 'TEAM MASALA WINS!' if exp['masala'] > exp['tadka'] else 'TEAM TADKA WINS!' if exp['tadka'] > exp['masala'] else 'IT’S A TIE!'
        check(f'[{pid}] winner: {w}', pg.text_content('#winner') == w, pg.text_content('#winner'))
    check('no JS errors', not errs, errs)
    b.close()

print('\nFAILURES:', fails if fails else 'none')
raise SystemExit(1 if fails else 0)
