from playwright.sync_api import sync_playwright
import json, os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = os.environ.get('DESI_FEUD_URL') or (ROOT / 'desi-feud.html').as_uri()
# Expected questions and points come from the library's default Family set: the first game in a category
# plays its first set's first 5 questions in order. A game is 5 rounds; rounds 3 and 5 are double.
LIB = json.loads((ROOT / 'tests' / 'fixtures' / 'desi-feud-library-top5.json').read_text(encoding='utf-8'))
R = next(p for p in LIB['packs'] if p['id'] == 'family-v2')['rounds'][:5]
N_ANS = 5
def A(r, i): return R[r]['a'][i][0]      # answer text, round r (0-based), answer i
def P(r, i): return R[r]['a'][i][1]      # base points
P00, P01, P02 = P(0, 0), P(0, 1), P(0, 2)
D0, DL = P(2, 0), P(2, N_ANS - 1)       # round 3 (double): first and last answers
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(extra)) if extra else ''))
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.goto(URL)
    pg.evaluate("localStorage.clear()"); pg.reload()

    def sc(): return int(pg.text_content('#tile-masala .tscore')), int(pg.text_content('#tile-tadka .tscore'))
    def ans(i): pg.click(f'#answers [data-i="{i}"]')
    def ctl(sel): pg.click(sel)
    def dock(a, wait=700):
        pg.wait_for_timeout(wait); pg.click(f'#dockInner [data-action="{a}"]')
    def found(i): return 'found' in pg.get_attribute(f'#answers [data-i="{i}"]', 'class')
    def active(): return 'masala' if 'active' in pg.get_attribute('#tile-masala','class') else ('tadka' if 'active' in pg.get_attribute('#tile-tadka','class') else None)
    def nstrikes(): return pg.eval_on_selector_all('#strikes .x.on', 'e => e.length')
    def banner(): return pg.text_content('#banner')

    # 1 Initial
    check('initial scores 0-0', sc() == (0,0))
    check('round 1 question', pg.text_content('#question') == R[0]['q'], pg.text_content('#question'))
    check('masala active at start', active() == 'masala')
    check(f'all {N_ANS} answers visible with points', pg.eval_on_selector_all('#answers .ans', 'e=>e.length') == N_ANS and pg.text_content('#answers [data-i="0"] .pval') == str(P00))

    # 2 Award + no double score
    ans(0); check(f'award {A(0,0)} {P00} to masala', sc() == (P00,0), sc())
    check('answer marked found', found(0))
    ans(0); ans(0)
    check('re-tap does not score twice', sc() == (P00,0), sc())
    ans(1); check(f'award {A(0,1)} {P01}', sc() == (P00+P01,0))

    # 3 Undo
    ctl('#c-undo'); check('undo removes last answer', sc() == (P00,0) and not found(1) and found(0), sc())

    # 4 Strikes + dock lock + steal success via answer
    dock('strike', 0); dock('strike', 0)
    check('2 strikes recorded', nstrikes() == 2)
    dock('strike', 0)
    check('3 strikes', nstrikes() == 3)
    check('three-strikes banner', 'THREE STRIKES' in banner(), banner())
    pg.click('#dockInner [data-action="steal"]')  # immediate accidental tap must be ignored
    check('dock lock ignores instant tap', active() == 'masala' and 'THREE STRIKES' in banner())
    ans(2); check('answers locked at 3 strikes before STEAL', sc() == (P00,0) and not found(2))
    check('steal control enabled', pg.is_enabled('#c-steal'))
    dock('steal')
    check('steal switches to tadka', active() == 'tadka' and 'STEALING' in banner(), banner())
    ans(2)  # third answer
    check(f'steal success: tadka gets {P00}+{P02}, masala 0', sc() == (0,P00+P02), sc())
    check('stolen banner', 'STOLEN' in banner())
    ans(3); check('no scoring after round over', sc() == (0,P00+P02) and not found(3))

    # 5 Undo steal -> steal mode, then steal fail
    ctl('#c-undo')
    check('undo steal restores scores + steal mode', sc() == (P00,0) and 'STEALING' in banner() and active() == 'tadka', (sc(), banner()))
    ctl('#c-sfail')
    check(f'steal fail: masala keeps {P00}', sc() == (P00,0) and 'STEAL FAILED' in banner())
    # undo steal fail then cancel steal
    ctl('#c-undo'); check('undo steal fail -> steal mode', 'STEALING' in banner())
    pg.click('#banner [data-action="cancelSteal"]')
    check('cancel steal returns to masala, 3 strikes', active() == 'masala' and nstrikes() == 3)
    ctl('#c-reset'); check('reset strikes', nstrikes() == 0)
    # unstrike via tapping X column
    dock('strike', 700); dock('strike', 0); pg.click('#strikes'); check('tap strikes removes one', nstrikes() == 1)

    # 6 Steal success button (no answer)
    dock('strike',0); dock('strike',0)
    dock('steal'); ctl('#c-sok')
    check('STEAL SUCCESS button transfers bank only', sc() == (0,P00), sc())

    # 7 Next round / alternate team
    dock('next')
    check('round 2', 'ROUND 2' in pg.text_content('#rnum') and pg.text_content('#question') == R[1]['q'])
    check('round 2 starts tadka', active() == 'tadka')
    check('round 2 strikes reset', nstrikes() == 0)
    ctl('#c-swap'); check('switch team -> masala', active() == 'masala')
    pg.click('#tile-tadka'); check('tap tile -> tadka', active() == 'tadka')
    check('undo disabled when round has nothing (cannot touch previous round)', not pg.is_enabled('#c-undo') and sc() == (0,P00))

    # 8 Double points round 3
    ctl('#c-next')
    check('round 3 double badge', 'DOUBLE POINT ROUND' in pg.text_content('#badge') and pg.is_visible('#badge'))
    check(f'double row shows {D0} × 2 = {D0*2}', f'{D0} × 2' in pg.text_content('#answers [data-i="0"] .pmul') and pg.text_content('#answers [data-i="0"] .pval') == str(D0*2))
    a0 = active()
    ans(0)
    exp = (0, P00 + D0*2) if a0 == 'tadka' else (D0*2, P00)
    check(f'{A(2,0)} adds {D0*2} on double round', sc() == exp, (a0, sc()))
    ans(N_ANS - 1); exp2 = (exp[0], exp[1]+DL*2) if a0=='tadka' else (exp[0]+DL*2, exp[1])
    check(f'{A(2,N_ANS-1)} adds {DL*2} ({DL}x2)', sc() == exp2, sc())

    # 9 Manual adjust
    before = sc()
    ctl('#c-plus'); pg.click('#adjModal [data-team="masala"]'); pg.click('#adjChips [data-v="20"]'); pg.click('#adjApply')
    check('+20 to masala', sc() == (before[0]+20, before[1]), sc())
    ctl('#c-minus'); pg.click('#adjModal [data-team="tadka"]'); pg.fill('#adjAmt', '7'); pg.click('#adjApply')
    check('-7 from tadka (typed amount)', sc() == (before[0]+20, before[1]-7), sc())
    ctl('#c-undo'); check('undo manual adjustment', sc() == (before[0]+20, before[1]))
    ctl('#c-plus'); pg.click('#adjModal [data-action="closeModal"]'); check('cancel adjust no change', sc() == (before[0]+20, before[1]) and not pg.is_visible('#adjModal'))

    # 10 Clear board round 4 (all 5 answers)
    ctl('#c-next')
    for i in range(N_ANS): ans(i)
    check('board cleared banner', 'BOARD CLEARED' in banner())
    check('dock shows NEXT after clear', pg.is_visible('#dockInner [data-action="next"]'))

    # 11 Notes persist per round
    pg.click('#notes summary'); pg.fill('#notesText', 'Aunty argued about AC'); 
    ctl('#c-prev'); check('notes empty on round 3', pg.input_value('#notesText') == '')
    ctl('#c-next'); check('notes restored on round 4', pg.input_value('#notesText') == 'Aunty argued about AC')

    # 12 Persistence across reload
    s_before = sc(); r_before = pg.text_content('#rnum')
    pg.reload()
    check('state persists after reload', sc() == s_before and pg.text_content('#rnum') == r_before and found(0))

    # 13 Go to final
    ctl('#c-next')
    check('round 5 final badge (also double)', 'FINAL ROUND' in pg.text_content('#badge') and 'DOUBLE' in pg.text_content('#badge') and pg.text_content('#question') == R[4]['q'])
    check('next label is FINAL RESULTS', 'FINAL RESULTS' in pg.text_content('#c-next'))
    ctl('#c-next')
    check('final screen visible', pg.is_visible('#final'))
    fm, ft = int(pg.text_content('#fs-masala .n')), int(pg.text_content('#fs-tadka .n'))
    w = pg.text_content('#winner')
    expw = 'TEAM MASALA WINS!' if fm > ft else 'TEAM TADKA WINS!' if ft > fm else 'IT’S A TIE!'
    check('winner announcement correct', w == expw, (fm, ft, w))
    pg.click('#final [data-action="finalBack"]'); check('back to game from final', not pg.is_visible('#final'))

    # 14 Restart (confirm)
    ctl('#c-restart'); check('restart asks to confirm', pg.is_visible('#confirmModal'))
    pg.click('#confirmModal [data-action="closeModal"]'); check('keep playing keeps scores', sc() == (fm, ft))
    ctl('#c-restart'); pg.click('#restartYes')
    check('restart resets everything', sc() == (0,0) and 'ROUND 1' in pg.text_content('#rnum') and not found(0))

    # 15 Tie + play again
    for _ in range(5): ctl('#c-next')
    check('tie announced', pg.text_content('#winner') == 'IT’S A TIE!')
    # tadka win
    pg.click('#final [data-action="finalBack"]'); ctl('#c-plus'); pg.click('#adjModal [data-team="tadka"]'); pg.click('#adjApply'); ctl('#c-next')
    check('tadka wins announced', pg.text_content('#winner') == 'TEAM TADKA WINS!')
    pg.click('#final [data-action="playAgain"]')
    check('play again resets', sc() == (0,0) and not pg.is_visible('#final') and 'ROUND 1' in pg.text_content('#rnum'))

    check('no JS errors', not errs, errs)
    b.close()

print('\nFAILURES:', fails if fails else 'none')
