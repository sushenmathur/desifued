# Build the wider DESI FEUD game around the working host controller, without breaking it

**Date:** 2026-11-02
**Status:** PLANNED
**Ticket(s):** none
**Epic:** none
**Chain:** `standalone-51c0242b` seq `1` (same as paired handoff)
**Context:** See `HANDOFF_desi-feud-host-game_2026-11-02.md` for the session data, test results, the state model and the full requirements from the brief.

---

## Problem Statement

A complete host-only DESI FEUD game exists as one offline HTML file (`desi-feud.html`, 943 lines). It passes 57/57 functional checks and has no layout failures at 320, 375 and 390 px. Sushen now wants Claude Code to "design the interactive game around it". The scope of "around it" is **unconfirmed**. The most likely reading is a player-facing board that hides answers until the host taps them on the phone. Any extension has to keep every host-side requirement intact: all answers visible to the host, one-handed use, undo, steal arithmetic, and no external libraries or internet.

## Key Findings

- All game rules are derived from one ordered ledger (`S.ledger`) plus per-round state (`S.rounds[r]`). A second view only needs a **snapshot of `S`** to render everything. → drives Phase 3
- `info(r)` and `scores()` are pure functions of `S`, so a board view can reuse them unchanged. → drives Phase 2, 3
- CSS classes are global, and a class collision (`.final`) already caused a full-screen bug once. New views need namespaced classes or a scoped root. → drives Phase 3
- The test suites are the behaviour contract, and they caught a real bug the screenshots alone would have missed. They must stay green after every phase. → drives every phase
- The brief forbids a backend and internet access. Same-device sync (BroadcastChannel) needs nothing extra; cross-device sync (phone → TV) needs *some* relay. That's a product decision for Sushen. → drives Phase 2
- Real iOS Safari is untested: sound, the silent switch, fonts and persistence. → drives Phase 4

## Anti-Goals (What NOT To Do)

- **Don't hide answers in the host view** or add a "reveal" step for the host. The brief says twice that answers must never be hidden from the host. Hiding belongs only in a separate player view.
- **Don't convert to React or a bundler-dependent stack, or add CDN libraries or web fonts.** The brief requires one self-contained file with no external libraries or internet. If Sushen relaxes this, record it in the next handoff first.
- **Don't swap undo for snapshot or restore semantics.** That was considered and rejected because it reverts strikes and team switches made after the award.
- **Don't change the steal arithmetic or the "answers locked at 3 strikes" rule** without Sushen asking. Both are tested decisions.
- **Don't start Phase 3 before the direction is confirmed** (Phase 2 gate).

## Plan

### Phase 1: Baseline the repo and lock the contract
**Goal:** a git baseline of the untouched v1, with both suites green, before any change.
**Why this approach:** every later phase gets checked against the 57/57 and layout-clean baseline. The handoff shows the suite is what found the Round 15 overlay bug.

- `git init`, then commit the package as-is: `desi-feud.html`, `tests/`, `CLAUDE.md`, `plans/handoffs/`. Commit message: "v1 host game baseline (57/57, layout clean)".
- Install the test dependencies with `pip install playwright && python -m playwright install chromium`.
- Run `python tests/test_game.py`, then `python tests/test_layout.py`. Run them **separately**, as each takes about 40–60 s.
- Optionally add `tests/run_all.sh` to run both one after the other, exiting non-zero if either fails.
- Don't edit `desi-feud.html` in this phase.

**Files / objects:** none changed (`tests/run_all.sh` is optional).
**Validates with:** `FAILURES: none` and `LAYOUT FAILURES: none`.
**Rollback:** n/a (nothing changes).

### Phase 2: Confirm direction and choose a sync approach (GATE)
**Goal:** get Sushen's answer to the handoff's Open Questions #1–2 and pick an architecture before building.
**Why this approach:** "around it" is ambiguous, and the sync choice decides whether the "no backend" rule bends. Building first risks throwing the work away.

- Ask Sushen one concise question with options:
  - (a) player/TV board with answers hidden until revealed
  - (b) single-device extras: intro screen, face-off, team setup
  - (c) editable question packs
  - (d) Fast Money bonus round
  - (e) visual redesign
- If he picks **(a)**, ask which hardware setup he has. Then present the sync options with their trade-offs:

  | Option | Devices | Extra pieces | Breaks "no backend"? |
  |---|---|---|---|
  | A1 `BroadcastChannel` + `storage` event, `desi-feud.html#board` opened in a second window | Same browser/device only, e.g. a laptop on HDMI with host and board windows | none | No |
  | A2 Zero-dependency Node relay (`server.mjs` using Node's built-in `http`: host `POST /state`, board `EventSource /events`) on a laptop; phone and TV browser on the same Wi-Fi | Phone → laptop/TV | Node on a laptop; no internet | Yes, a local-only process |
  | A3 WebRTC data channel with manual QR/copy-paste signalling | Phone → any screen | none, but the UX is fiddly and there's no QR library without writing one | No, but high complexity |

- Recommend A1 as the cheapest proof and A2 if the phone must stay the remote. Wait for his choice.
- If he picks (b) to (e), skip the table and plan Phase 3 around that feature, keeping the same constraints.

**Files / objects:** none.
**Validates with:** a written decision appended to `CLAUDE.md` under "Decisions".
**Rollback:** n/a.

### Phase 3: Build the player board view (assumes (a) + A1; adapt to the decision)
**Goal:** `desi-feud.html#board` shows a read-only, game-show board driven live by the host view, while the host view stays behaviourally identical.
**Why this approach:** a hash route in the same file keeps "one self-contained file". It also reuses `info()` and `scores()` directly, because the ledger snapshot fully describes the game (Key Findings 1–2).

- **Routing:** on load and on `hashchange`, `location.hash === '#board'` renders the board root. Otherwise the host renders as today. The hash name `board` is plain ASCII and not a reserved name.
- **Broadcast from the host:** in `commit()`, after `save()`, post `{S, event}` on a `BroadcastChannel('desi-feud')`.
  - `event` is the last action (`award`, `strike`, `steal`, `stealFail`, `undo`, `next`, `final`), so the board can animate the right thing.
  - Also rely on the `storage` event as a fallback.
- **Board UI** (namespaced classes, `.bd-*`, so nothing collides with `.final`-type names):
  - large scoreboard
  - round number with the DOUBLE or FINAL badge
  - the question
  - 7 numbered tiles showing **only the number and a blank** until found, then a flip to show the answer, its points and the team
  - a full-screen ❌ ×N on each strike
  - a THREE STRIKES / STEAL banner
  - a "STOLEN!" or "STEAL FAILED" result
  - the final champions screen with confetti
- **Undo on the board:** a found tile flips back to blank. Strikes are re-rendered from the state, never counted locally.
- **Host addition:** a small "📺 Open board" control (in Host controls, not the dock) that opens `#board` in a new window. Keep touch targets at least 44 px.
- **Board layout:** landscape-first (TV 16:9), readable from 3–4 m: question text at least 4vw and tiles at least 7vh tall. The board needs no input.
- **Edge cases:**
  - the board opens mid-game: it requests a snapshot, and the host replies with the current `S`
  - the host reloads: the board keeps the last snapshot until the next message
  - the board must never write to `localStorage['desi-feud-v1']`
- **If A2 was chosen instead:** add `server.mjs` (Node built-ins only), have the host `fetch('POST /state')` in `commit()`, and have the board use `EventSource`. Show a connection indicator on the host. Keep A1 as the fallback when no server is reachable.

**Files / objects:** `desi-feud.html` (router, broadcast in `commit()`, board render and CSS); `server.mjs` only if A2.
**Validates with:**
- Existing suites unchanged: 57/57 and `LAYOUT FAILURES: none`.
- New `tests/test_board.py`. Open the host and `#board` in two pages of the same Playwright context, then check:
  - tiles are blank at the start
  - tapping host answer 0 makes board tile 0 show "Spices / Masala" and 30
  - undo blanks it again
  - 3 strikes show 3 ❌
  - steal → STOLEN banner with the correct points
  - next → new question
  - Round 15 → final screen with the same winner text as the host
**Rollback:** `git revert` the Phase 3 commits. The v1 baseline from Phase 1 is intact.

### Phase 4: Real-device verification and polish
**Goal:** confidence that it works at the party, on Sushen's iPhone and screen.
**Why this approach:** the handoff lists real iOS Safari as unverified (sound, silent switch, Avenir Next Condensed, localStorage in the artifact frame, emoji rendering).

- Give Sushen a 10-step on-device checklist:
  - open the host on the iPhone
  - lock and unlock the phone, and check that state persists
  - toggle sound, and test the silent switch
  - play a double round, a steal and an undo
  - open the board on the TV/laptop and confirm the reveals sync within about 1 s
  - complete Round 15 and check the final screen
- Fix the open small-screen issue: at 320×568 in steal mode the answers start below the fold. Consider auto-scrolling the board into view when entering steal mode, or a more compact banner when `max-height:600px`.
- Bump `KEY`/`v` if the state shape changed in Phase 3, so old saves don't load into the new code.
- Re-publish or hand over the file however Sushen prefers (the claude.ai artifact or a file).

**Files / objects:** `desi-feud.html`; tests updated if behaviour intentionally changed (with Sushen's agreement).
**Validates with:** all suites green, plus Sushen's checklist confirmed on his devices.
**Rollback:** revert the individual polish commits.

## Dependencies & Order

Phase 1 → Phase 2 (needs Sushen's answer) → Phase 3 → Phase 4. Phase 4's small-screen fix can run in parallel with Phase 3, since it's host-only CSS. No other teams are involved, and this is not WorkPac work.

## Risks & Mitigations

- **Scope ambiguity.** High likelihood, since the request is one line. Mitigation: the Phase 2 gate, with one concise multiple-choice question.
- **A cross-device need conflicts with "no backend".** Medium likelihood. Mitigation: present A1/A2/A3 honestly; A2 runs on the local network only, with no internet or accounts.
- **Regressions in the host view from shared CSS or JS.** Medium likelihood, as it happened once with `.final`. Mitigation: `.bd-*` namespacing, and run both suites after every commit.
- **BroadcastChannel only syncs within one browser profile.** Certain, by design. Mitigation: be clear that A1 needs both windows in the same browser on the same device.
- **iOS differences from Chromium.** Medium likelihood. Mitigation: the Phase 4 on-device checklist.

## Success Criteria

- **Minimum:** the v1 host behaviour is unchanged. That means 57/57 functional, `LAYOUT FAILURES: none` at 320/375/390, and still one self-contained file with no external requests.
- **Full (if board chosen):** the board view syncs every host action (award, undo, strike, steal, fail, next, final) in the `test_board.py` checks, and on Sushen's hardware within about 1 s.
- **Mobile:** host touch targets stay at least 44 px, there's no horizontal scroll, and the dock tap-guard is preserved.
- **Sushen confirms** it's ready to run on party night.

## Quick Start

```
# Restore context
Read CLAUDE.md → HANDOFF_desi-feud-host-game_2026-11-02.md → this plan

# Read before Phase 1
desi-feud.html (ROUNDS, fresh, info, scores, A{}, render, commit)
tests/test_game.py, tests/test_layout.py

# Baseline to compare against
57/57 PASS; LAYOUT FAILURES: none

# Verify starting state
python tests/test_game.py && python tests/test_layout.py

# First concrete action
git init && git add -A && git commit -m "v1 host game baseline (57/57, layout clean)", run both suites, then ask Sushen the Phase 2 direction question
```
