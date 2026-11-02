from playwright.sync_api import sync_playwright
import os, pathlib
URL = os.environ.get('DESI_FEUD_URL') or (pathlib.Path(__file__).resolve().parents[1] / 'desi-feud.html').as_uri()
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
    check('round 1 question', 'overseas' in pg.text_content('#question'))
    check('masala active at start', active() == 'masala')
    check('all 7 answers visible with points', pg.eval_on_selector_all('#answers .ans', 'e=>e.length') == 7 and pg.text_content('#answers [data-i="0"] .pval') == '30')

    # 2 Award + no double score
    ans(0); check('award Spices 30 to masala', sc() == (30,0), sc())
    check('answer marked found', found(0))
    ans(0); ans(0)
    check('re-tap does not score twice', sc() == (30,0), sc())
    ans(1); check('award Pickle 20', sc() == (50,0))

    # 3 Undo
    ctl('#c-undo'); check('undo removes last answer', sc() == (30,0) and not found(1) and found(0), sc())

    # 4 Strikes + dock lock + steal success via answer
    dock('strike', 0); dock('strike', 0)
    check('2 strikes recorded', nstrikes() == 2)
    dock('strike', 0)
    check('3 strikes', nstrikes() == 3)
    check('three-strikes banner', 'THREE STRIKES' in banner(), banner())
    pg.click('#dockInner [data-action="steal"]')  # immediate accidental tap must be ignored
    check('dock lock ignores instant tap', active() == 'masala' and 'THREE STRIKES' in banner())
    ans(2); check('answers locked at 3 strikes before STEAL', sc() == (30,0) and not found(2))
    check('steal control enabled', pg.is_enabled('#c-steal'))
    dock('steal')
    check('steal switches to tadka', active() == 'tadka' and 'STEALING' in banner(), banner())
    ans(2)  # Snacks 18
    check('steal success: tadka gets 30+18, masala 0', sc() == (0,48), sc())
    check('stolen banner', 'STOLEN' in banner())
    ans(3); check('no scoring after round over', sc() == (0,48) and not found(3))

    # 5 Undo steal -> steal mode, then steal fail
    ctl('#c-undo')
    check('undo steal restores scores + steal mode', sc() == (30,0) and 'STEALING' in banner() and active() == 'tadka', (sc(), banner()))
    ctl('#c-sfail')
    check('steal fail: masala keeps 30', sc() == (30,0) and 'STEAL FAILED' in banner())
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
    check('STEAL SUCCESS button transfers bank only', sc() == (0,30), sc())

    # 7 Next round / alternate team
    dock('next')
    check('round 2', 'ROUND 2' in pg.text_content('#rnum') and 'wedding' in pg.text_content('#question'))
    check('round 2 starts tadka', active() == 'tadka')
    check('round 2 strikes reset', nstrikes() == 0)
    ctl('#c-swap'); check('switch team -> masala', active() == 'masala')
    pg.click('#tile-tadka'); check('tap tile -> tadka', active() == 'tadka')
    check('undo disabled when round has nothing (cannot touch previous round)', not pg.is_enabled('#c-undo') and sc() == (0,30))

    # 8 Double points round 4
    ctl('#c-next'); ctl('#c-next')
    check('round 4 double badge', 'DOUBLE POINT ROUND' in pg.text_content('#badge') and pg.is_visible('#badge'))
    check('double row shows 30 × 2 = 60', '30 × 2' in pg.text_content('#answers [data-i="0"] .pmul') and pg.text_content('#answers [data-i="0"] .pval') == '60')
    a0 = active()
    ans(0)
    exp = (0, 90) if a0 == 'tadka' else (60, 30)
    check('Biryani adds 60 on double round', sc() == exp, (a0, sc()))
    ans(6); exp2 = (exp[0], exp[1]+10) if a0=='tadka' else (exp[0]+10, exp[1])
    check('Gulab Jamun adds 10 (5x2)', sc() == exp2, sc())

    # 9 Manual adjust
    before = sc()
    ctl('#c-plus'); pg.click('#adjModal [data-team="masala"]'); pg.click('#adjChips [data-v="20"]'); pg.click('#adjApply')
    check('+20 to masala', sc() == (before[0]+20, before[1]), sc())
    ctl('#c-minus'); pg.click('#adjModal [data-team="tadka"]'); pg.fill('#adjAmt', '7'); pg.click('#adjApply')
    check('-7 from tadka (typed amount)', sc() == (before[0]+20, before[1]-7), sc())
    ctl('#c-undo'); check('undo manual adjustment', sc() == (before[0]+20, before[1]))
    ctl('#c-plus'); pg.click('#adjModal [data-action="closeModal"]'); check('cancel adjust no change', sc() == (before[0]+20, before[1]) and not pg.is_visible('#adjModal'))

    # 10 Clear board round 5
    ctl('#c-next')
    for i in range(7): ans(i)
    check('board cleared banner', 'BOARD CLEARED' in banner())
    check('dock shows NEXT after clear', pg.is_visible('#dockInner [data-action="next"]'))

    # 11 Notes persist per round
    pg.click('#notes summary'); pg.fill('#notesText', 'Aunty argued about AC'); 
    ctl('#c-prev'); check('notes empty on round 4', pg.input_value('#notesText') == '')
    ctl('#c-next'); check('notes restored on round 5', pg.input_value('#notesText') == 'Aunty argued about AC')

    # 12 Persistence across reload
    s_before = sc(); r_before = pg.text_content('#rnum')
    pg.reload()
    check('state persists after reload', sc() == s_before and pg.text_content('#rnum') == r_before and found(0))

    # 13 Go to final
    for _ in range(10): ctl('#c-next')
    check('round 15 final badge', 'FINAL ROUND' in pg.text_content('#badge') and 'become' in pg.text_content('#question'))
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
    for _ in range(15): ctl('#c-next')
    check('tie announced', pg.text_content('#winner') == 'IT’S A TIE!')
    # tadka win
    pg.click('#final [data-action="finalBack"]'); ctl('#c-plus'); pg.click('#adjModal [data-team="tadka"]'); pg.click('#adjApply'); ctl('#c-next')
    check('tadka wins announced', pg.text_content('#winner') == 'TEAM TADKA WINS!')
    pg.click('#final [data-action="playAgain"]')
    check('play again resets', sc() == (0,0) and not pg.is_visible('#final') and 'ROUND 1' in pg.text_content('#rnum'))

    check('no JS errors', not errs, errs)
    b.close()

print('\nFAILURES:', fails if fails else 'none')
