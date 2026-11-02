# DESI FEUD: host-controlled Family Feud–style party game, v1 built, tested and published; handing to Claude Code to build the wider game around it

**Date:** 2026-11-02
**Status:** COMPLETED (v1 host game) → next stage IN PROGRESS (direction to confirm)
**Ticket(s):** none (personal project, not WorkPac work)
**Epic:** none
**Chain:** `standalone-51c0242b` seq `1`
**Parent:** `none — first in chain`
**Prior chain:** none — first in chain
**Environment:** claude.ai chat (mobile app). No repo, no git. Built in a Linux sandbox, tested with Playwright + headless Chromium.

---

## Reference Documents

- **Original brief:** pasted into the chat as a text document ("Create a fully interactive, mobile-friendly party game called DESI FEUD…"). It is NOT in this package. Its requirements are captured in full under *Code / System Analysis → Requirements from the brief* below. If you want the verbatim text, ask Sushen to paste it.
- **Published artifact:** https://claude.ai/artifact/C1F4DghtAfFcfMMj4wh3pp. It's private to Sushen's claude.ai account, and Claude Code **cannot fetch it** (needs a claude.ai login). The identical source is `desi-feud.html` in this folder (943 lines, 53,580 bytes, sha256 prefix `dd0910ac4225`).
- **This package:** `desi-feud.html`, `tests/test_game.py`, `tests/test_layout.py`, `CLAUDE.md`, this handoff and `PLAN_desi-feud-host-game_2026-11-02.md`.

## The Goal

Sushen is hosting an in-person party game for 6 people (2 teams of 3: TEAM MASALA and TEAM TADKA). He runs it from his iPhone as the host. The v1 goal was a **single self-contained HTML/CSS/JS file** that works offline with no backend, login, API or external libraries. In it the host sees every survey answer and its points, taps an answer when a player says it, and the scores, strikes, steals, double-point rounds, undo and final winner all update automatically. That v1 is done, tested and published.

The new request (verbatim): **"Share the artefact to Claude code to design the interactive game around it"**. Claude Code should take this working host controller as the core and build the wider interactive game experience around it. Sushen hasn't said exactly what "around it" means. The leading interpretation, still unconfirmed, is a **player-facing board / big-screen display** that keeps answers hidden until the host reveals them, driven by the host phone. See Open Questions. Confirm the direction before building beyond Phase 1 of the plan.

## Where We Are

- `desi-feud.html` is complete: one file holding inline `<style>` and an inline IIFE `<script>`, with no external requests of any kind (no fonts, no CDNs).
- All 15 rounds from the brief are transcribed exactly. Each has 7 answers, and points match the brief. Rounds 4, 8 and 12 are double (`x: 2`). Round 15 is flagged `fin: true` and shows a "🏆 FINAL ROUND" badge.
- **Host mode:** the question, all 7 answers and their points are always visible. Nothing is hidden behind a reveal (the brief insisted on this).
- **Answer tap:** checks whether the answer was already awarded, marks it FOUND (green, India-green palette) and adds the points to the playing team, with the ×2 multiplier on double rounds. The scoreboard updates and the action goes into the undo history (the ledger).
- **Double rounds:** each row shows `30 × 2 =` above `60`, and 60 is what gets added. The question card gets an orange glow and a "🔥 DOUBLE POINT ROUND 🔥" badge.
- **Scoreboard:** a sticky bar at the top with both team tiles. The active tile is filled with the team colour (Masala saffron `#ff8f1f→#ff6a00`, Tadka rani pink `#ff4fa3→#d4157a`) and shows "▶ PLAYING", or "🎯 STEALING" during a steal. Score changes pop and float a "+N" / "−N".
- **Strikes:** shown as three ❌ stacked in the middle of the scoreboard. On each strike a full-screen red ❌ flashes and a buzzer sounds. At 3 strikes a "🚨 THREE STRIKES! STEAL CHANCE" banner appears.
- **Steal flow:** STEAL (enabled only at 3 strikes) switches to the other team. If the host then taps an answer, the steal succeeds automatically: the stealing team gets the original team's round points (`bank`) plus the answer's points, and the original team loses its bank. There are also a STEAL SUCCESS button (bank only, for judgement calls), a STEAL FAIL button (original team keeps its points) and a "Cancel steal" link.
- **Undo:** reverses the last scoring action **in the current round**, whether that's an answer, steal, steal fail or manual adjustment. Undoing a steal or steal fail puts the round back into steal mode.
- **Manual ± points:** a bottom sheet with a team toggle, quick chips (5/10/20/30/50/100), a ±1 stepper and a number input (1–999). Adjustments go into the ledger, so they can be undone.
- **Round controls (grid below the answers):** NEXT ROUND (on Round 15 it reads 🏆 FINAL RESULTS), SWITCH TEAM, RESET STRIKES, STEAL, STEAL SUCCESS, STEAL FAIL, UNDO LAST ANSWER, + POINTS, − POINTS, ◀ PREVIOUS ROUND and RESTART GAME. Buttons are disabled when they don't apply.
- **Context-aware bottom dock** (fixed, for one-handed use). The big button always shows the next step: ❌ STRIKE during play, then 🎯 STEAL after 3 strikes, then STEAL FAIL / STEAL SUCCESS during a steal, then NEXT ROUND ▶ once the round is over. UNDO and SWITCH / RESET sit beside it.
- **Final screen:** "🏆 DESI FEUD CHAMPIONS", both scores, the winner card with a 👑, then "TEAM MASALA WINS!", "TEAM TADKA WINS!" or "IT’S A TIE!", with PLAY AGAIN and "‹ Back to the game". Canvas confetti runs for up to 7 s.
- **Host notes:** a collapsible `<details>` per round. Notes are saved and are not needed to play.
- **Extras added beyond the brief:**
  - State saves to localStorage (`desi-feud-v1`).
  - Web Audio sound effects, with a mute toggle.
  - Tapping a team tile makes it the playing team.
  - Tapping the ❌ column removes one strike.
  - ◀ PREVIOUS ROUND.
  - A 650 ms dock tap-guard (see Key Decisions).
- **Tests:** `tests/test_game.py` = **57/57 PASS**. `tests/test_layout.py` = **0 failures** at 320×568, 375×667 and 390×844, checked across 7 states each. Both suites were re-run 2× in a row from the package folder and stayed stable.
- **Published** via the claude.ai Artifact tool (favicon 🪔, title "DESI FEUD · Indian Family Edition").
- **Not yet verified:**
  - on a real iPhone / iOS Safari (only Chromium mobile emulation)
  - Avenir Next Condensed rendering
  - Web Audio behaviour with the silent switch
  - localStorage inside the published claude.ai artifact frame

## What We Tried (Chronological)

1. **Read the frontend-design skill**, then designed to the brief's pinned palette: deep navy, saffron, gold and white. The brief's own visual direction overrides the skill's "avoid defaults" advice. Result: a dark navy page with a subtle gold mandala SVG pattern, a tricolour bunting ("toran") strip and a gold-gradient italic condensed logo.
2. **State model, first choice: ledger-derived state.** Every scoring event is appended to `S.ledger`. Scores, found answers and the round phase are all *derived*. Result: undo becomes "remove the last ledger entry for this round", with no inverse arithmetic to get wrong. This worked first time in the tests.
3. **Considered snapshot undo** (deep-copy state before each award) and **rejected it.** If the host awarded an answer, then struck, then pressed undo, the snapshot would also wipe the strike. The brief says undo should "remove the last awarded answer… do not reset the entire round".
4. **Built and ran the functional Playwright suite.** First run: a FAIL/timeout at `ctl('#c-undo')` in Round 2. Cause: the **test** was wrong, not the game. UNDO is correctly *disabled* when the current round has no entries. The test was changed to assert `not is_enabled('#c-undo')`.
5. **Second run: timeout clicking `#c-next` on Round 15.** Playwright reported `<span id="badge" class="badge final"> … intercepts pointer events`. Diagnosis with `elementFromPoint` and rects showed the badge's bounding box was **0..844 × 0..390, i.e. the whole viewport**.
   - **Root cause:** a CSS class collision. The round badge used `class="badge final"`, and the results overlay was `.final{position:fixed;inset:0;z-index:90}`. On Round 15 the badge turned into a full-screen overlay that covered the game.
   - **Fix:** renamed the overlay class `.final` → `.finale` and the badge class `.badge.final` → `.badge.fin`. This was a **real user-facing bug**, caught only by the test suite.
6. **Re-ran the suites:** 57/57 PASS, and layout clean at all 3 widths.
7. **Screenshot review at 320 px, steal mode:** the steal banner was too tall. The "Cancel steal" link was `display:block` with a 44 px min-height plus margins.
   - **Fix:** `display:inline-flex; vertical-align:middle; min-height:44px; margin:-12px 0 -12px 8px`. The tap target stays 44 px while adding about 20 px to the line box.
8. **Short screens:** added `@media (max-height:700px)` to tighten the brand header, question card and banner title. Even so, at 320×568 in steal mode the answers start below the fold. Logged as an open issue.
9. **Published** with the Artifact tool. Delivered to Sushen with a short summary.
10. **Packaging for Claude Code (this turn):**
    - Copied both test scripts into `tests/` and made them path-independent (`DESI_FEUD_URL` / `DESI_FEUD_SHOTS` env vars).
    - The layout test **flaked once** at 390 px: `steal` wasn't found in the dock. Cause: after three quick NEXT ROUND clicks, the strike taps landed inside the deliberate **650 ms dock tap-guard**, so they were ignored. That's the guard working as designed. Fixed in the test with `wait_for_timeout(700)` before the strikes.
    - Added a non-zero exit code on layout failures.
    - Running both suites 3× in one shell command exceeded the sandbox's 300 s limit (each suite takes about 40–60 s). Run them separately.

## Key Decisions

- **Single self-contained HTML file.** The brief demanded it: no backend, database, login, API, internet or external libraries. Rejected: a React/JSX artifact (needs ES modules and libraries) and Google Fonts (needs internet). Typography uses the system stack: `"Avenir Next Condensed"` (Heavy 800 on iOS) for display, `-apple-system` for body text.
- **Points go to the playing team immediately on tap.** This follows the brief, not classic Family Feud's "bank then award at round end". A steal transfers `banked[from]`, meaning only the points the original team earned this round. Any points already awarded to the stealing team that round stay put.
- **Answer taps are blocked at 3 strikes until STEAL is pressed.** The host gets a toast: "Three strikes. Tap 🎯 STEAL first". Rejected: letting a tap still award the controlling team, which would let the game score points that shouldn't count. RESET STRIKES gives the host an escape hatch for house rules.
- **In steal mode, tapping an answer = steal success, resolved automatically.** This keeps the host workflow fast. STEAL SUCCESS and STEAL FAIL buttons are still provided "if needed" (the brief's words).
- **Undo is scoped to the current round.** Rejected: a global undo, because it could silently change a previous round the host can't see. ◀ PREVIOUS ROUND exists for going back.
- **The starting team alternates by round index.** Even rounds start with MASALA and odd rounds with TADKA (index 0 = Round 1 = MASALA). The host overrides with SWITCH TEAM or by tapping a team tile.
- **Switch team and team-tile taps are disabled during a steal or after the round is over.** This prevents a state mismatch when undoing a steal. Undoing a steal also restores `rs.active = e.to` defensively.
- **Context-aware dock plus a 650 ms tap-guard after any change of phase, round or final screen.** This stops a fast extra tap on STRIKE from firing the STEAL button that appears in the same spot. It's tracked through `dockLockUntil` in the delegated click handler.
- **Sound is on by default.** `navigator.audioSession.type = 'playback'` was deliberately *not* set: it would stop any party music playing from the same phone. Side effect: the iPhone silent switch mutes the effects.
- **RESTART GAME asks for confirmation in a bottom sheet; PLAY AGAIN on the final screen doesn't.** The final screen is deliberate. Both clear scores, rounds and notes, but the sound on/off preference carries over.
- **Accessibility:** all controls are real `<button>`s with `aria-label`s (team tiles include score and playing state), answers carry `aria-pressed`, toasts use `role="status"`, and there's a visible `:focus-visible` gold outline. `prefers-reduced-motion` disables animations and confetti.
- **WorkPac brand rules were not applied.** This is a personal party game and the brief specified its own palette. Org instructions still apply to any chat/prose: Australian English.

## Evidence & Data

**Test results**

| Suite | Viewports | Result |
|---|---|---|
| `tests/test_game.py` (functional) | 390×844, mobile emulation, touch | 57 PASS / 0 FAIL, no JS console errors |
| `tests/test_layout.py` (overflow + 44 px targets) | 320×568, 375×667, 390×844 | `scrollWidth == viewport width` in all 7 states per width; 0 buttons/summaries under 44×44 |
| Stability | both suites, 2 consecutive runs from package folder | identical results |

**Functional checks covered (all PASS):** initial state; scores and question; award 30; re-tap blocked (scored once only); undo; strikes 1–3; banner; dock tap-guard ignoring an instant tap; answers locked at 3 strikes; steal through an answer (0, 48); no scoring after round over; undo steal → steal mode; steal fail; undo steal fail; cancel steal; reset strikes; tap ❌ to remove one strike; STEAL SUCCESS button (bank only → (0, 30)); next round alternates team; switch team; team-tile tap; undo disabled in an empty round; double round (Biryani +60, Gulab Jamun +10); +20 / −7 adjustments; undo adjustment; cancel adjustment; board cleared; notes saved per round; reload keeps state; Round 15 badge and label; final winner text; back from final; restart confirm and cancel; restart; tie; TADKA wins; play again.

**Steal arithmetic worked example (from the test run):** Round 1, MASALA found Spices (30), 3 strikes, TADKA steals with Snacks (18). Result: MASALA 30 → 0, TADKA 0 → 48 (bank 30 + 18).

**Dock (fixed bottom bar) by phase**

| Phase (`info().phase`) | Left | Big button | Right |
|---|---|---|---|
| `play` | ↶ UNDO (disabled if round empty) | ❌ STRIKE | ⇄ SWITCH |
| `strikes` | ↶ UNDO | 🎯 STEAL + stealing team name (pulsing gold) | ↺ RESET |
| `steal` | — | ✖ STEAL FAIL (red) | ✅ STEAL SUCCESS (green) |
| `cleared` / `stolen` / `defended` | ↶ UNDO | NEXT ROUND ▶ (or 🏆 FINAL RESULTS on Round 15) | — |

**Found-row and banner copy (keep consistent in any new view)**

| Situation | Text shown |
|---|---|
| Found answer row | `✓ FOUND · MASALA +30` / `🎯 STOLEN · TADKA +40` |
| Play hint | "Answer called out? Tap it below. Wrong? ❌ STRIKE." |
| 3 strikes | "🚨 THREE STRIKES! STEAL CHANCE · TEAM X can steal N points. Tap 🎯 STEAL." |
| Steal mode | "🎯 TEAM X IS STEALING · One answer for N points. On the board? Tap it. Not there? Tap STEAL FAIL." + Cancel steal |
| Results | "🎉 BOARD CLEARED!", "🎯 STOLEN! TEAM X takes N points", "🛡️ STEAL FAILED · TEAM X keeps N points" |
| Blocked taps (toasts) | "Already awarded ✓", "Three strikes. Tap 🎯 STEAL first", "Round over. Tap NEXT ROUND ▶", "Nothing to undo in this round" |

**Colour tokens (`:root`)**

| Token | Hex | Use |
|---|---|---|
| `--bg` / `--bg2` | `#060b24` / `#0b1438` | page / sheets |
| `--card` / `--card2` | `#0f1a48` / `#16235c` | cards, buttons |
| `--saffron` / `--saffron2` | `#ff8f1f` / `#ff6a00` | MASALA, primary actions |
| `--gold` / `--gold2` | `#f5c542` / `#ffe08a` | accents, points, STEAL |
| `--green` / `--green-bg` / `--green-bg2` | `#22c06a` / `#0b5631` / `#10703f` | FOUND rows, success |
| `--pink` / `--pink2` | `#ff4fa3` / `#d4157a` | TADKA |
| `--red` | `#ff3b3b` | strikes |
| `--ink` | `#1d0e00` | dark text on saffron |

**Screenshots:** regenerated by `tests/test_layout.py` into `$DESI_FEUD_SHOTS` (default `/tmp`), named `s_{width}_{r1|r4strikes|r4steal|r4stolen|controls|adjust|r12|final}.png`.

## Code / System Analysis

**Requirements from the brief (must not regress):**
- Name "🇮🇳 DESI FEUD", tagline "Survey Says… Indian Family Edition!". Two teams of 3: TEAM MASALA and TEAM TADKA.
- Host sees ALL answers and points all the time. One big tappable row per answer. Tapping marks it FOUND, changes its colour, adds points to the current team, updates the score and blocks a second award.
- Score always visible, with the active team highlighted.
- One prominent ❌ STRIKE button that counts up. Show ❌ ❌ ❌. At three strikes show "🚨 THREE STRIKES! STEAL CHANCE". Provide RESET STRIKES.
- STEAL switches the team. A successful steal transfers the round's accumulated points; a failed one lets the original team keep them. Provide STEAL SUCCESS and STEAL FAIL buttons.
- 15 rounds, exact data. Double rounds 4, 8 and 12 with a visible badge and the per-row sum ("30 × 2 = 60").
- Bottom controls: NEXT ROUND, SWITCH TEAM, RESET STRIKES, STEAL, STEAL SUCCESS, STEAL FAIL, UNDO LAST ANSWER, RESTART GAME, + POINTS and − POINTS.
- Final screen: "🏆 DESI FEUD CHAMPIONS", both teams' points, then "TEAM X WINS!" or "IT’S A TIE!", and PLAY AGAIN.
- Design: deep navy, saffron, gold, white text, Indian touches, large type, rounded cards, big touch targets, emojis used sparingly (🇮🇳 🪔 🎉 🏆 🔥).
- Mobile: works from 320 px up, no horizontal scroll, buttons at least 44 px, no hover-dependent interactions, everything by tap, one-handed.
- Optional Host Notes per round.

**State shape** (`localStorage['desi-feud-v1']`):
```js
S = { v:1, r:0..14, final:false, sound:true,
      ledger:[ /* in order */ ],
      rounds:[ { active:'masala'|'tadka', strikes:0..3, stealing:false, stealFrom:null|team, notes:'' } ×15 ] }
// ledger entry types
{type:'answer',    r, a, team, pts}            // pts already ×multiplier
{type:'steal',     r, a|null, pts, from, to, bank}
{type:'stealFail', r, from, to}
{type:'adjust',    r, team, pts}               // signed
```
- `scores()`: answer and adjust add `pts` to the team. A steal adds `pts + bank` to `to` and subtracts `bank` from `from`.
- `info(r)` returns `{rs, entries, found{a→{team,pts,stolen?}}, banked{masala,tadka}, resolved, phase, over, pot}`.
- **Phase precedence:** `resolved` (stolen/defended) > all 7 found (`cleared`) > `rs.stealing` (`steal`) > `strikes>=3` (`strikes`) > `play`. `over` = stolen, defended or cleared.
- `load()` rejects the saved state if `v !== 1` or the round count doesn't match `ROUNDS.length`. **Any change to `ROUNDS` or the state shape must bump the key or the version.**
- **Actions** (`A.*`, dispatched by one delegated click listener on `[data-action]`): award, strike, unstrike, pickTeam, swap, resetStrikes, steal, cancelSteal, stealOk, stealFail, undo, next, prev, adjust, adjTeam, adjChip, adjStep, adjApply, closeModal, restartAsk, restartYes, playAgain, finalBack and sound.
- **Rendering:** `render()` rebuilds the answer list and dock with `innerHTML` on each `commit()` (= `save()` + `render()`). The notes textarea is only written when the round changes, so typing doesn't lose focus.
- **Gotcha:** CSS class names are global. The `.final` collision shows that class names used for state (badge variants) must not clash with layout classes.
- **Sound:** `fx.{ding,buzz,steal,fail,whoosh,undo,win}` use oscillator tones through a lazily created `AudioContext`, which is created on the first user gesture.
- **Safe areas:** `viewport-fit=cover`, root padding via `env(safe-area-inset-*)`, sticky scoreboard `top: env(safe-area-inset-top)`, a `body::before` strip behind the status bar, and the dock padded by `env(safe-area-inset-bottom)`.

## Files Changed

### Source code
- `desi-feud.html`: the entire game (CSS, about 260 lines; markup, about 120 lines; JS, about 560 lines).

### Tests
- `tests/test_game.py`: 57 functional assertions driven by Playwright through the real DOM (clicks, score text, classes, banner text, final winner, persistence across reload).
- `tests/test_layout.py`: horizontal-overflow and touch-target checks at 3 phone sizes across 7 game states, plus screenshots. Exits 1 on any failure.

### Data & results
- Screenshots go to `$DESI_FEUD_SHOTS` (default `/tmp`). Nothing is committed.

### Config / infrastructure
- `CLAUDE.md`: project rules for Claude Code.
- No build step, package.json or server. Tests need `pip install playwright && python -m playwright install chromium`.

## User Feedback & Preferences (REQUIRED)

From the brief, in Sushen's words:
- "Do not just give me instructions or explain how to build it. Build the actual working interactive game."
- "The answers must NOT be hidden from me." / "Do NOT hide the answers behind a reveal button." *This applies to the HOST view. A player board, if built, is a separate view.*
- "The UNDO button is important." / "Do not reset the entire round."
- "Make this very easy to operate on a phone." / "The host should be able to operate the entire game with one hand." / "Keep the host workflow extremely fast."
- "It should feel fun and energetic without becoming visually cluttered." / "don’t overdo the emojis".
- "Do not give me a tutorial."
- "Before finishing, test all of these…", followed by a 12-item checklist. Sushen expects verification, not claims.

This turn: "Share the artefact to Claude code to design the interactive game around it."

Working style: Sushen prefers concise, action-oriented responses and moves straight to execution on clear tasks without intermediate check-ins. Use Australian English in prose.

## Where We're Going

1. Set up the repo from this package and run both test suites to confirm the baseline (57/57, layout clean).
2. Confirm with Sushen what "design the interactive game around it" means. Default proposal: a player-facing board that reveals answers as the host taps them, with the phone staying the controller.
3. Pull the game rules and data out into a testable module **without changing behaviour**, so a second view can share them.
4. Build the agreed experience (see PLAN) while keeping the host controller's requirements and the test suites green.
5. Verify on a real iPhone (Safari) before party night, especially sound, fonts and persistence.

## Risks & Blockers

- **"No backend, no internet" vs a second screen.** Syncing a phone to a TV/laptop board without any server is hard. Same-device options (BroadcastChannel / storage events) only work between tabs in one browser. Cross-device options need a local relay or WebRTC with manual signalling. This needs Sushen's call.
- **Untested on real iOS Safari.** Emoji rendering, Avenir Next Condensed, Web Audio and the silent switch, and `backdrop-filter` could all differ from headless Chromium.
- **Saved-state compatibility.** Changing `ROUNDS` or the state shape without bumping `desi-feud-v1` / `v` could load stale state; `load()` only checks `v` and the round count.
- **Small screens.** At 320×568 in steal mode the answers start below the fold.

## Open Questions

- What exactly should "the interactive game around it" be? For example:
  - (a) a player/TV board with hidden answers revealed by the host
  - (b) a richer single-device experience: intro screen, face-off buzzer round, team setup / renaming
  - (c) editable question packs
  - (d) a Fast Money bonus round
  - (e) visual redesign only

  Owner: Sushen.
- If a board is wanted, which hardware? A laptop on HDMI with the phone as remote (cross-device), or a laptop running both windows (same device)? Is a tiny local server acceptable, given the original "no backend" rule?
- Should team names and colours be editable, or stay fixed as MASALA / TADKA?
- Is the published claude.ai artifact still the delivery target, or will Claude Code's output be hosted or run elsewhere?

## Quick Start for Next Session

```
# Context to restore
Read CLAUDE.md, this handoff, then PLAN_desi-feud-host-game_2026-11-02.md

# Key files / objects to look at first (not exhaustive — check adjacent ones too)
desi-feud.html → ROUNDS array, fresh(), info(), scores(), the A{} actions object, render()
tests/test_game.py → the behaviour contract (57 checks)
tests/test_layout.py → the mobile contract (320/375/390, 44 px targets)

# Evidence to reference
Baseline: 57/57 PASS; LAYOUT FAILURES: none

# Verify current state
pip install playwright && python -m playwright install chromium
python tests/test_game.py    # expect "FAILURES: none"
python tests/test_layout.py  # expect "LAYOUT FAILURES: none" (run separately; ~40–60 s each)

# Next action
git init + commit the untouched v1 as the baseline, run both suites, then ask Sushen to confirm the direction (Open Questions #1–2) before Phase 2.
```
