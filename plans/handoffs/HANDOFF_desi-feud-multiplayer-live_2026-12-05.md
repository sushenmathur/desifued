# DESI FEUD: from a single-phone host game to a live multiplayer party game (player phones, face-off, packs, Ding and Flip, Pi hosting), all merged and live on Render

**Date:** 2026-12-05
**Status:** COMPLETED (everything merged to `main`, PRs #1–#15). The next work is whatever Sushen asks for next, plus the open items under "Where We're Going".
**Ticket(s):** none (personal project, not WorkPac work)
**Epic:** none
**Chain:** `standalone-51c0242b` seq `2`
**Parent:** `HANDOFF_desi-feud-host-game_2026-11-02.md`
**Prior chain:** `HANDOFF_desi-feud-host-game_2026-11-02.md` > this
**Environment:** Claude Code (cloud) @ `sushenmathur/desifued` / branch `claude/admiring-wright-13ulxx` (identical to `main` at `dafa725`)

---

## Stale References

Identifiers from the parent handoff (seq 1) that no longer exist. This is flag-only; what replaced each is explained in the sections below.

- `ROUNDS` (the inline 15-round array of 7-answer questions): not found as `const ROUNDS`. Questions now live in `LIBRARY`, generated from `tests/fixtures/desi-feud-library-top5.json`. (`NROUNDS` and `ROUND_IDX` exist but are different things.)
- "15 rounds, doubles 4, 8 and 12, `fin` on round 15": no longer true. A game is 5 rounds, doubles on 3 and 5, and the final is round 5.
- State shape `S = { v:1, r, final, sound, ledger, rounds[] }`: `S.v` is now **11** with many added fields (see Code / System Analysis).
- `tests/test_game.py` "hard-codes the old questions and points": no longer; it reads them from the library fixture.
- The parent's plan Phase 3 "board view `desi-feud.html#board` with `BroadcastChannel`": never built. The direction changed to player phones plus a Node relay.

## Since Last Handoff

- **Parent step 1 (repo + baseline):** done. v1 committed as `7f1da1f`, "v1 host game baseline (57/57, layout clean)". The baseline was 57/57 functional and `LAYOUT FAILURES: none`.
- **Parent step 2 (confirm direction):** answered differently from the parent's default (a TV board). Sushen chose a **player view on each player's own phone**: join page with name and team allocation, buzzer face-off, scores and strikes on phones, and 2 or 3 strikes. He also chose a **free cloud host**, which relaxed the brief's "no backend".
- **Parent step 3 (extract rules into a module):** NOT done. The host stays one self-contained HTML file. A sanitised `publicView()` is sent to the server instead, so there was no need to share code.
- **Parent step 4 (build the agreed experience):** done, then extended over about 15 feature rounds. Each was merged as its own PR.
- **Parent step 5 (real iPhone checks):** done incrementally by Sushen. He confirmed on his iPhone: the pack picker, the face-off, skip, sounds (after finding the silent-switch issue), the rules pop-up fix, the stale-label fix, and Ding and Flip.
- **Risks that materialised:** iOS Safari specifics bit three times: audio needing a tap, the silent switch, and `100vh` taller than the visible screen. The parent's warning about CSS class collisions was right twice more: a `.me` clash, and a `[hidden]` attribute overridden by `display:inline-block`.

## Reference Documents

- `CLAUDE.md` (repo root): project rules plus a **Decisions log that is the authoritative history of every product decision.** Read it first; it's long but precise.
- `plans/handoffs/HANDOFF_desi-feud-host-game_2026-11-02.md` and `PLAN_desi-feud-host-game_2026-11-02.md`: seq 1, the v1 build in claude.ai chat.
- `DESIGN.md`: spec for the player landing page (Family Feud styling), written with the `web-design` skill, with `CLAUDE.md` overriding the skill.
- `DEPLOY.md`: Render deployment (the backup). `DEPLOY-PI.md`: Raspberry Pi and Cloudflare Tunnel deployment (the intended primary, not yet confirmed as set up).
- **Uploaded files** (in the old container's uploads; re-upload if needed, though all are now in the repo):
  - `files.zip`: the v1 package from chat (`desi-feud-claude-code.zip`, plus the handoff and plan)
  - `desi-feud-after-dark.json`, `desi-feud-family-v2.json`, `desi-feud-kids-au.json`: the earlier 7-answer packs, superseded and deleted from the repo
  - `desi-feud-library-top5.json`: the current library, now at `tests/fixtures/`
  - two screenshots: the Family Feud logo reference, and Sushen's iPhone bug screenshots
- **Third-party skill installed:** `~/.claude/skills/web-design` (github.com/KAOPU-XiaoPu/web-design, commit `22a4f48`). It was inspected before install: clean, Chinese-language, pushes CDNs, Google Fonts and Unsplash, which `CLAUDE.md` forbids. **It was installed in the old container only and is gone now.** Re-clone it if needed.

## The Goal

Sushen (Senior BA at WorkPac; this is a **personal** project) is hosting an in-person, Family Feud–style Indian party game for about 6 people in two teams, **TEAM MASALA** and **TEAM TADKA**. He runs it from his iPhone as host, with the host page always showing every answer.

This session turned the single-file host controller into a **live multiplayer game**:
- players join on their own phones
- a face-off buzzer for two nominated players per round
- hidden answers that "Ding and Flip" when the host reveals them
- question packs by category: Family, Kids, After Dark 18+, X-Rated 18+
- sounds, and a festive Family Feud–styled landing page

It's served by a zero-dependency Node relay on Render, with a Raspberry Pi plus Cloudflare Tunnel set-up ready as the primary host.

Sushen's end state is a reliable party night: he hosts from his iPhone, guests join on their phones via a link, everything syncs live, and nothing breaks on iPhone Safari.

## Where We Are

- **All work merged:** `main` = `dafa725` ("Merge pull request #15"). The branch `claude/admiring-wright-13ulxx` is identical, the working tree is clean, and there are no open PRs.
- **Live on Render:** https://desi-feud.onrender.com. Host at `/host`, players at `/`. Render auto-deploys from `main`. Sushen confirmed each merged feature live on his iPhone; the last confirmations were Ding and Flip, sounds on silent, the rules fix and the leave fix. X-Rated was merged, but its live confirmation hadn't arrived at handoff time.
- **`desi-feud.html` (host, 1,548 lines, single self-contained file):**
  - the v1 ledger game
  - waiting room / START GAME
  - category picker (4 categories)
  - 5-round games dealt from `LIBRARY` (105 questions)
  - doubles on rounds 3 and 5, and the final on 5
  - face-off card + ⚡ BUZZER ON
  - ⤼ SKIP QUESTION
  - 2/3 strikes setting
  - Players panel (move/remove)
  - host PIN sheet
  - sounds that play even with the silent switch on
  - live mode only when served by `server.mjs` (probes `/api/hello`)
  - **still works fully offline from `file://`**
- **`player.html` (962 lines):**
  - Family Feud–styled landing page (blue oval, DESI / FEUD in gold Georgia serif, bigger "SUSHEN’S", MASALA vs TADKA strip, typewriter tagline, spotlight join card, personalised "JOIN AS …", 🪔 diya easter egg, canvas fireworks)
  - waiting room
  - face-off card + BUZZ! for nominees only
  - **Ding and Flip** answer panels
  - sounds with an iOS unlock chip and a mute button
  - 📜 How to play pop-up, which states the 5-round rules
  - final screen
- **`server.mjs` (189 lines, Node built-ins only):**
  - SSE relay; in-memory state; one game per process
  - routes `/`, `/play`, `/host`, `/healthz`, `/api/hello`, `/api/events`, and `/api/{state,join,leave,buzz,move,kick}`
  - optional `HOST_PIN` sent in the `x-host-pin` header
  - `buzz.allowed` enforcement: a 403 for non-nominees
- **Question library:** `tests/fixtures/desi-feud-library-top5.json` holds 7 sets × 15 = **105 questions**, each with 5 answers totalling 100, highest first. Categories:

  | Category key | Sets | Questions |
  |---|---|---:|
  | `family-v2` (default) | `family-v2`, `family-2` | 30 |
  | `kids-au` | `kids-au`, `kids-au-2` | 30 |
  | `after-dark` | `after-dark`, `after-dark-2` | 30 |
  | `after-dark-x` (X-Rated) | `after-dark-x` | 15 |
- **State:** `S.v = 11`, `KEY = 'desi-feud-v1'` (the key name was never changed; only `S.v` was bumped). Older saves don't load.
- **Tests:** 10 Playwright suites in `tests/`, plus `run_all.sh`. **All green at the last run (2026-11-07):**
  - game 57/57
  - layout: no failures at 320, 375 and 390 px
  - multiplayer 104/104
  - reveal 23/23
  - player_sound 17/17
  - host_sound 10/10
  - skip 22/22
  - packs 51/51
  - all_packs 22/22
  - shuffle 53/53
- **Pi deployment files** are in the repo (`deploy/pi/install.sh`, `desi-feud.service`, `update.sh`, `DEPLOY-PI.md`). **Sushen has not reported running them yet.** Target: https://desifeud.sushenmathur.com via Cloudflare Tunnel.
- **`DESIGN.md`** documents the landing page; `CLAUDE.md` has the full decisions log.
- **Not in the repo (lost with the old container):**
  - the library generator `genlib.py` (reproduced below in Code / System Analysis)
  - the mockup builder scripts `apply_landing.py`, `apply_reveal.py` and `make_mockup.py` (their output is already merged into the HTML)
  - the `web-design` skill install
- **This new container** has no Python Playwright installed. The browsers are at `/opt/pw-browsers` (chromium-1243), and Node's Playwright is 1.63.0, so run `pip install playwright==1.63.0`.
- **GitHub access changed:** the built-in GitHub MCP tools are retired for this org. Use **`gh api` REST** (GraphQL is refused, so `gh pr …` porcelain fails). PRs were previously created and merged with `mcp__github__create_pull_request` / `merge_pull_request`.
- **The network policy blocks `desi-feud.onrender.com` (and `desifeud.sushenmathur.com`)** from the cloud container: proxy 403 on CONNECT. You can't test the live site from here; Sushen tests on his phone.

## What We Tried (Chronological)

Each item ends with its PR number on `main`.

**Early: multiplayer foundation**

1. **Phase 1 baseline.**
   - The repo already had an "Initial commit" with a README, so `git init` wasn't needed. The v1 package from the zip was copied in and committed (`7f1da1f`).
   - **Gotcha:** `pip install playwright` gave 1.64.1, which wants `chromium_headless_shell-1248`, while the pre-installed browser is 1243. **Fix:** `pip install playwright==1.63.0` (it matches the Node Playwright 1.63.0) with `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`.
   - Baseline: game 57/57 in 32 s, layout clean in 68 s.
2. **Direction.** A TV board was the parent's suggestion; Sushen chose player phones plus a free cloud host.
   - **Architecture:** the host stays authoritative (ledger in `localStorage`) and POSTs a sanitised public view to a zero-dependency Node relay. Players get it over SSE.
   - A **separate `player.html` holds no answers**, so view-source can't leak them. The alternative, a hash route in the same file, was rejected because the answers would be in the page source.
   - Live mode only switches on if `/api/hello` returns `{app:'desi-feud'}`, so `file://` and the claude.ai artifact stay offline v1.
3. **Buzzer test flake.** The BUZZ! button's `scale` pulse made Playwright report "element is not stable" (30 s timeout). **Fix:** the pulse animates a `box-shadow` ring instead.
4. **GitHub Pages request.** Rejected: Pages is static-only and can't run the relay, and the repo is private (Pages needs Pro). Sushen chose **Render only**. A `render.yaml` blueprint and `DEPLOY.md` were added. (#1)
5. **"Test it on desifeud.onrender.com" / "desi-feud.onrender.com".** Blocked by the container's network policy (proxy 403). The remote-test mode `DESI_FEUD_BASE` / `DESI_FEUD_PIN` was added to `test_multiplayer.py` anyway. (#2)
6. **Rename.** "Sushen’s DESI FEUD", keeping the "FEUD" spelling; the user typed "Fued". "SUSHEN’S" became a small gold kicker above the logo so it fits at 320 px. The final-screen title was first split badly ("SUSHEN’S DESI / FEUD CHAMPIONS"), then fixed with a `<br>`. (#2)
7. **Waiting room / START GAME.** `S.started`; the dock's big button reads ▶ START GAME; scoring is locked in the lobby. The public view strips `q` and `tiles` until START. Starting with an empty team asks to confirm.
   - **Bug caught by the new test:** `#c-next`, `#c-plus` and `#c-minus` stayed `disabled` after leaving the lobby. Their `disabled` state is now explicitly `= LOBBY`.
   - **Test gotcha:** players left over from the earlier game made both teams non-empty, so the confirm never showed. The test now kicks players first. (#3)

**Mid: question content and the face-off**

8. **Shuffle on RESTART / PLAY AGAIN** (later superseded by dealing).
   - `S.order` was a permutation of 15; the first game kept the brief's order; doubles and the final stayed by position.
   - Test gotcha: right after a reload the state isn't saved yet, so checks waited for the first commit.
   - The v3 → v4 migration check was wrong because the save only updates on the next action; the test was changed to check data carried over via notes. (#4)
9. **After Dark 18+ pack.** The pack picker is an **inline card, not a modal**, because a modal on first load would block every click in `test_game.py`.
   - "18+" sits beside "SUSHEN’S", since there was no room beside the logo at 320 px.
   - **Bug:** the `.pk-tag` `display:inline-block` overrode the `[hidden]` attribute, so "18+" showed on the Original pack. Fix: `.pk-tag[hidden]{display:none}`.
   - Old saves rejected at v5, at Sushen's request, replacing the migrations. (#4)
10. **Family (new default), Kids (6–10), After Dark.** The original 15-round set was **removed** because players saw it in testing.
    - `test_game.py` was made data-driven from the fixture, keeping all 57 checks.
    - `test_all_packs.py` smoke test added; at the time, each category in a 15-round game came to MASALA 800 vs TADKA 1,000. (#5)
11. **Festive landing + rules pop-up + face-off nominees.** Mockup first, at Sushen's request.
    - Canvas fireworks: the first version was too faint because rockets burst off-screen. Fixed by giving each rocket a burst height between 10% and 50% of the screen, and a gentler fade (0.13).
    - Placeholder "e.g. SuPar".
    - Rules text was shown to Sushen before commit.
    - **Face-off per Family Feud rules:** the host picks one player per team (pre-selected, rotating by round) and taps ⚡ BUZZER ON. Only those two get BUZZ!; `server.mjs` returns 403 for others.
    - **Bug (`.me` class collision):** the nominee's face-off card was squeezed by the header's `.me{max-width:58%}`. Renamed to `.bzface-me` / `.bzface-live`.
    - **Test gotcha:** "round 2: exactly the two nominees" failed because an earlier "move player" test had put all three players on TADKA. The test now expects one nominee per team that has players.
    - Shell gotcha: `pkill -f "PORT=8951"` killed the tool's own shell (exit 144). (#6)
12. **Question hidden until BUZZER ON.** `rs.shown`. The public view sends `q:''` and `qHidden:true` during a pending face-off. Skipping the face-off (an answer or strike first) shows the question immediately. (#7)
13. **SKIP QUESTION** (v1). Swapped with a random **unplayed later** round; Sushen chose "move to a later round". Confirm sheet; blocked while the round has answers. (#8)

**Mid-late: sounds and the landing redesign**

14. **Player-phone sounds.** Players never had strike or correct-answer sounds.
    - Added the host's sounds, an unlock on any tap, a "🔇 Tap here to turn on game sounds" chip, a mute button, and `audioSession.type='playback'`.
    - **Effects moved into `effects()`**, which runs once per host update, because `render()` also runs on player-list updates and replayed the strike flash.
    - The test locks autoplay with `--autoplay-policy=user-gesture-required` and records `OscillatorNode.start` types. (#9)
15. **Host sounds "not playing" on the iPhone.**
    - Cause 1: the silent switch. v1 deliberately respected it so it wouldn't stop party music. Sushen confirmed: "ok works now when the silent switch was turned off". **Decision reversed:** the host sets `playback` too.
    - Cause 2: `ac()` only resumed from `'suspended'`, not iOS `'interrupted'`. Now it resumes from anything that isn't `'running'`.
    - The test fakes the `'interrupted'` state, and the old code fails it. (#9)
16. **Landing redesign with the `web-design` skill.**
    - The skill wanted Google Fonts, Unsplash, GSAP and vue-bits; **`CLAUDE.md` won**: system fonts, inline SVG, hand-written CSS and canvas.
    - `DESIGN.md` written first. Sushen asked for an **interactive mockup before commit**, then sent the Family Feud logo: "make Sushen's slightly bigger and make Desi feud in the family feud styling".
    - **Bugs caught on the way:**
      - inline-block letter spans let the title break mid-word ("DESI FE / UD"); fixed with nowrap per word
      - `white-space:nowrap` on the title caused sideways scroll at 390 px
      - with reduced motion, elements stayed hidden through their `animation-delay`; fixed with `animation:none`
      - after applying it: the team slide-in widened the page during its entrance (scrollWidth 510–587); fixed with `overflow-x:clip`
      - a CSS comment containing "Diwali" (the Family round-1 answer!) tripped the "no answer text in player DOM" test (#10)

**Late: bugs, library and deployment**

17. **iPhone bug: rules pop-up cut off and unscrollable.**
    - Cause: `max-height: calc(100dvh-24px); max-height: calc(100vh-24px)`. The second line won, and iOS `100vh` is taller than the visible area.
    - Fix: `max-height:100%` of the `inset:0` overlay.
    - The regression test imitates a 120 px toolbar; the old CSS put the sheet top at **−94 px**, the fixed CSS at +23 px.
    - The test later flaked once mid-slide-up (+1.65 px); it now waits 450 ms. (#11)
18. **iPhone bug: stale "JOIN AS SUSHEN" after Leave.** Setting `.value=''` in code fires no `input` event. Fixed with `syncJoinLabel()` called on input, from `showJoin()`, and on `pageshow`. (#11)
19. **Library top5 and 5-round games.** The 5-answer library replaced all packs.
    - **Interpretation** (stated to Sushen, not objected to): 5 rounds; doubles 3 and 5 **by position**; first game = first set's questions 1–5 in order; later games deal 5 random unseen questions (`S.seen`); SKIP draws from the category library.
    - Round 5 is final AND double, so the badge reads "🏆 FINAL ROUND · 🔥 DOUBLE POINTS".
    - `test_game.py` kept all 57 checks with the route changed.
    - **The smoke test checks the inline data equals the fixture** (it evaluates the JS block with node) and plays every question.
    - How to play updated mid-turn at Sushen's request. (#12)
20. **Ding and Flip.**
    - Two-sided panels with `rotateX` (`dfFlip`, 0.62 s overshoot); a bell ding at 280 ms; shine, then the points pop; undo flips back; round end flips the rest open in sequence 0.18 s apart.
    - Mockup harness: the real `player.html` with a fake `EventSource`/`fetch` and a pretend-host panel.
    - **Bug found in the mockup:** a full `innerHTML` rebuild cut flips short when another update arrived. **Fix: per-panel diff (`tileBase`).**
    - The ding lands 240 ms after the flip starts in the test; `test_reveal.py` fails on the old page. (#13)
21. **Raspberry Pi hosting** (plan mode).
    - Sushen chose: server only, public at desifeud.sushenmathur.com, Pi 4/5, **Cloudflare Tunnel**, Render as the backup.
    - **Verified here:** `bash -n` and ShellCheck 0.11 clean; `systemd-analyze verify` clean; the server under the Pi's exact env (`HOST=127.0.0.1`) refused the LAN IP; `test_multiplayer.py` in remote mode with the PIN passed **98/98**.
    - Gotcha: `pkill -f "node server.mjs"` killed the tool shell again (exit 144). (#14)
22. **X-rated questions.**
    - First mixed into After Dark (15 questions; After Dark became 45, 9 games) (#14).
    - Then, because "it’s hard to find in after dark 18+", made **its own X-Rated category** (#15): After Dark back to 30, X-Rated 15, 3 games before repeats, tagline "Survey Says… Strictly X-Rated Edition!".
    - "No merge to render" was ambiguous; asked; the answer was "Merge, so Render goes live".

## Key Decisions

- **Player phones + Node relay instead of a TV board or `BroadcastChannel`.** A TV board was offered first; Sushen chose phones. `BroadcastChannel` (same device only) and WebRTC (fiddly signalling) were rejected.
- **The host stays authoritative and the server is dumb.** The relay stores only the latest public view, the players and the buzz winner, in memory. The host re-sends its view on reconnect, so restarts lose nothing. Rejected: server-side game logic, which would duplicate the ledger rules.
- **`player.html` is a separate file and never receives unrevealed answers** (`publicView()` strips them). Rejected: hash routing in `desi-feud.html`, because view-source would leak the answers.
- **Render free tier as the backup; Raspberry Pi + Cloudflare Tunnel as the intended primary.** Rejected: GitHub Pages (static only; the repo is private); router port-forwarding + Caddy (exposes the home IP; CGNAT risk); Tailscale Funnel (no custom domain).
- **Inline pack picker, not a modal,** so `test_game.py`'s clicks are never blocked and play is never interrupted.
- **The original 15 questions removed entirely** (players had seen them), not just hidden.
- **5-round games with doubles by position (rounds 3 and 5).** The library's `x`/`fin` markers (4/8/12/15) are ignored. First game in order, then random unseen deals.
- **SKIP:** first a swap with a later unplayed round (Sushen: "move to a later round"). Since the 5-round change, a random unused category question; the skipped one goes back into the pool.
- **Sounds play with the silent switch on** (host and players). This reversed v1's choice. Trade-off: music playing from the host phone itself pauses.
- **Mockups and screenshots before committing UI changes.** Sushen asked for this repeatedly; `CLAUDE.md` wins over third-party skills.
- **X-Rated: its own category** after first being mixed into After Dark. Content stays party-level innuendo, not graphic; consenting adults only; no real people.
- **`HOST_PIN` mandatory on the public Pi URL**: `install.sh` generates a random 6-digit PIN if none is given. Whether Render has a PIN set is unknown (see Open Questions).

## Evidence & Data

### PR / commit log (all on `main`)

| PR | Merge | Feature commit(s) | Content |
|---:|---|---|---|
| #1 | `18bb5bd` | `7f1da1f`, `3f04ad3`, `ed0c94e`, `bc0cd2c` | v1 baseline; `run_all.sh`; multiplayer (`server.mjs`, `player.html`, buzzer, 2/3 strikes); Render blueprint and `DEPLOY.md` |
| #2 | `8209ca9` | `41bedca`, `55ee534` | remote test mode; rename to Sushen’s DESI FEUD |
| #3 | `d488b06` | `b349d99` | waiting room / START GAME |
| #4 | `e1f3132` | `668e023`, `a033911` | shuffle on restart; After Dark 18+ pack + picker |
| #5 | `9c23cfe` | `b6964de` | Family/Kids/After Dark; original set removed; data-driven tests |
| #6 | `50cc427` | `bf48f51` | face-off nominees; festive landing; rules pop-up |
| #7 | `f6f6c6b` | `40536da` | question hidden until BUZZER ON |
| #8 | `51d96e6` | `7cd2b0b` | SKIP QUESTION |
| #9 | `fe8bf48` | `a80f470`, `cc91996` | player sounds; host sounds on silent + iOS resume |
| #10 | `099ccb4` | `0087812` | landing redesign (Family Feud title, `DESIGN.md`) |
| #11 | `758d7d2` | `4612ba4`, `5d1cb79` | iPhone rules pop-up fix; stale JOIN label fix |
| #12 | `d5df2b1` | `087fd41` | library top5, 5-round games, dealing |
| #13 | `28e7a13` | `46cf49b` | Ding and Flip |
| #14 | `c853dc3` | `68d6ceb`, `831f46f` | Raspberry Pi deploy files; X-rated set mixed into After Dark |
| #15 | `dafa725` | `27506b1` | X-Rated as its own category |

### Save-version history (`S.v`; `KEY` stays `desi-feud-v1`)

| v | Added | Old saves |
|---:|---|---|
| 1 | v1: `r`, `final`, `sound`, `ledger`, `rounds[]` | — |
| 2 | `maxStrikes`, `gid` | v1 migrated |
| 3 | `started` (waiting room) | v2 migrated |
| 4 | `order` (shuffle) | v3 migrated |
| 5 | `pack`, `picking`, `shuffled` | **rejected from here on** (Sushen's call) |
| 6 | Family/Kids/After Dark packs | rejected |
| 7 | `rs.face`, `rs.live` (face-off) | rejected |
| 8 | `rs.shown` (question hidden until BUZZER ON) | rejected |
| 9 | `qids`, `seen`; 5-round games, 5 answers | rejected |
| 10 | X-rated set in After Dark | rejected |
| 11 | X-Rated as its own category | rejected |

### Test suites at the last full run (2026-11-07)

| Suite | Checks | Covers |
|---|---:|---|
| `test_game.py` | 57 | v1 host behaviour contract (offline `file://`), data-driven from the fixture |
| `test_layout.py` | 3 widths × 7 states | no overflow; 44 px targets at 320, 375 and 390 px |
| `test_multiplayer.py` | 104 (98 in remote mode) | join, teams, waiting room, face-off, BUZZER ON reveal, buzz 403, hidden answers, steal, move/kick, reload, final, HOST_PIN, player layout, landing redesign, rules (iPhone toolbar), leave/label, no external requests, reduced motion |
| `test_reveal.py` | 23 | Ding and Flip: flip, ding timing, quick second reveal, strike, undo, steal, round end, reduced motion, 320 px longest answer |
| `test_player_sound.py` | 17 | player sounds with autoplay locked; `DING = ['sine','sine','triangle']` |
| `test_host_sound.py` | 10 | host ding/buzz, `audioSession` `playback`, resume from fake `'interrupted'`, mute |
| `test_skip.py` | 22 | skip semantics offline and live |
| `test_packs.py` | 51 | picker order and labels, tags, taglines, dealing per category, X-Rated, save v11, 320 px, live 18+ |
| `test_all_packs.py` | 22 | inline `LIBRARY` == fixture; plays all 105 questions (6/6/6/3 games) |
| `test_shuffle.py` | 53 | first game in order; doubles 3 and 5; 6 games = all 30 Family questions with no repeats; new cycle; reload; v8 save rejected |

The ten suites take about 6–8 min in total; `test_all_packs.py` alone takes about 75 s.

### Bugs found by tests and screenshots this session

| Bug | Found by | Fix |
|---|---|---|
| NEXT/±POINTS stayed disabled after the waiting room | `test_multiplayer` timeout on `#c-next` | `disabled = LOBBY` set explicitly |
| 18+ tag visible on the Original pack | `test_packs` | `.pk-tag[hidden]{display:none}` |
| Face-off card squeezed on the nominee's phone | screenshot | `.me` → `.bzface-me` (class collision) |
| Title broke "DESI FE / UD" | screenshot | each word nowrap |
| 390 px horizontal scroll | mockup check | removed title `nowrap` |
| Reduced motion: cards hidden for up to 1.6 s | screenshot | `animation:none` list |
| Page widened during team slide-in (scrollWidth 510/570/587) | `test_multiplayer` layout | `.join.lp{overflow-x:hidden;overflow-x:clip}` |
| "Diwali" in a CSS comment flagged as an answer leak | `test_multiplayer` | comment renamed |
| Rules sheet top at −94 px on iPhone | Sushen's screenshot → regression test | `max-height:100%` |
| Stale "JOIN AS SUSHEN" after Leave | Sushen's screenshot | `syncJoinLabel()` |
| Flip cut short by the next update | mockup quick check | per-panel diff `tileBase` |
| Host audio not resuming after iOS sleep | analysis | resume when `state !== 'running'` |

### Library facts

- 105 questions = 7 sets × 15. Every question: 5 answers, sum 100, non-increasing.
- **No duplicate question text across sets**, checked by the generator.
- The longest answer in family-v2 is "Dilwale Dulhania Le Jayenge (DDLJ)" (34 characters). It fits its panel at 320 px (`test_reveal`).
- In every 5-round game in `test_all_packs.py`, clearing every board gives **MASALA 500, TADKA 200**: MASALA plays rounds 1, 3 and 5 (100 + 200 + 200), TADKA rounds 2 and 4.
- The X-Rated round 1 question is "Name something people do to set the mood in the bedroom." and its tagline is "Survey Says… Strictly X-Rated Edition!".

### Measurements

- Ding lands **240 ms** after `dfFlip` starts (`test_reveal`; target 200–600 ms; code `DF_MID = 280`).
- The rules sheet top: **−94.35 px** with the old CSS and a 120 px toolbar, **+22.96 px** fixed (later run 25.65 px).
- Pi verification: server with `HOST=127.0.0.1` refused `192.0.2.2:8080`; `test_multiplayer` remote mode **98/98**; deployed host endpoint without PIN → **401**.
- Baseline v1: `test_game` 32 s, `test_layout` 68 s.

## Code / System Analysis

**Host state (`desi-feud.html`, `fresh(o)`):**
```js
{ v: 11, pack, picking: true, qids: [5 ids], seen: {cat: [ids]},
  r: 0, final: false, started: false, sound, ledger: [], maxStrikes: 2|3, gid,
  rounds: [{ active, strikes, stealing, stealFrom, notes, buzz, buzzN, face: {}, live: null, shown: false } ×5] }
```
- Ledger entries: unchanged from v1 (`answer` / `steal` / `stealFail` / `adjust`). `info(r)` and `scores()` are still pure.
- **Accessors:**
  - `PACK()` → `PACKS[S.pack]`, where `PACKS = LIBRARY`
  - `Q(r)` → `QBY[S.qids[r]]`
  - `multOf(r)` → 2 if `r` is in `DOUBLE_AT = [2,4]`
  - `isFinal(r)` → `r === LAST`, where `LAST = NROUNDS-1 = 4`
- **`deal(cat, seen, avoid)`:** first deal (empty `seen`) = the first 5 ids in order. After that, 5 random ids from those unseen and not in `avoid`; if fewer than 5 remain, `seen` resets (a new cycle).
- **`skipTargets()`:** category ids not in `S.qids`, unseen first. `skipYes` removes the old id from `seen` (so it can come back) and adds the new one.
- **Live mode:**
  - `NET.on` only after `/api/hello` returns `{app:'desi-feud'}`. `publish()` POSTs `/api/state` after every `commit()`.
  - `publicView()` strips unrevealed answer text. In the lobby: `q:''`, `tiles:[]`. In a pending face-off: `q:''`, `qHidden:true`.
  - `buzz: {id, open, winner, pending, face, allowed}`.
- **Face-off:**
  - `faceoffPending(I)` (live, started, round untouched, no buzz, not live, players present)
  - `nominees(r)` (pick, or a default rotating `list[r % n]`)
  - `buzzOpen(I)` requires `rs.live`
  - `faceGo` sets `rs.live` and `rs.shown`, and increments `buzzN` (a new buzz id)
- **Dock rule:** the big button is the next step: START GAME → ⚡ BUZZER ON → ❌ STRIKE → 🎯 STEAL → STEAL FAIL/SUCCESS → NEXT. The 650 ms guard (`dockLockUntil`) re-arms whenever the `key` changes; the key includes `LOBBY`, `faceoffPending` and `buzzOpen`.
- **`LOCKED`** (actions blocked in the lobby): award, strike, unstrike, pickTeam, swap, resetStrikes, steal, cancelSteal, stealOk, stealFail, undo, next, prev, adjust, reopenBuzz, facePick, faceGo, faceCancel.
- **Host audio:** `ac()` resumes when the state isn't `running`. `unlockAudio()` runs on `touchend`, `pointerup`, `click` and `keydown`, in the capture phase; it sets `audioSession.type='playback'` and plays a silent oscillator.

**Player (`player.html`):**
- `onState` → `effects(prev, P)` (once per host update) → `render()`. The `flipNow`, `unflipNow` and `bumpNow` sets are consumed by `render`.
- `tileBase` caches each panel's HTML without its animation class; a panel is replaced only if it changed or needs to animate.
- **Sounds:** `sfx(name)` = `fx[name]()` plus a `desifeud:sfx` page event (for tests). `fx.ding` is the bell: sine 1318.5 Hz for 1.1 s, sine 2637 Hz, triangle 1975.5 Hz.
- **Audio unlock:** `unlockAudio` on any tap; the chip `#sndChip`; the mute button `#sndBtn` (`localStorage['desi-feud-sound']`).
- **Player identity:** `localStorage['desi-feud-player'] = {id, name, team}`. The page re-registers on reload or after a server restart (`/api/join` with `rejoin:true`).
- **Namespaced classes:** landing `.lp-*` / `.fw-*`, rules `.rl-*`, face-off `.bzface-*`, flip panels `.df-*`, sound `.snd-*`.

**Server (`server.mjs`):**
- `PORT` (default 8080), `HOST` (default `0.0.0.0`), `HOST_PIN`. `MAX_PLAYERS` 40; `MAX_BODY` 64 KB.
- Ignores out-of-order host posts (by `seq`, within the same `gid`).
- Auto-balances teams with `smallerTeam()`.
- `/api/buzz`: 403 for non-nominees when `allowed` is set; the first valid buzz per buzz id wins.
- `/api/kick` sends a `kicked` SSE event to that player.
- SSE keep-alive ping every 20 s.

**Library generator (lost with the old container; recreate, e.g. as `tools/gen_library.py`).** It validates the fixture and prints the `const LIBRARY = {…};` block. Replace the block in `desi-feud.html` from `  const LIBRARY = {` to the first `\n  };\n` after it.
```python
import json, sys, pathlib
d = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
packs = {p['id']: p for p in d['packs']}
CATS = [('family-v2', 'Family', '', ['family-v2', 'family-2']),
        ('kids-au', 'Kids (6–10)', '', ['kids-au', 'kids-au-2']),
        ('after-dark', 'After Dark', '18+', ['after-dark', 'after-dark-2']),
        ('after-dark-x', 'X-Rated', '18+', ['after-dark-x'])]
assert sorted(packs) == sorted(s for _, _, _, sets in CATS for s in sets)
def js(s): return "'" + s.replace('\\', '\\\\').replace("'", "\\'") + "'"
ids, qs_all, out = set(), set(), []
for key, name, tag, sets in CATS:
    tagline = packs[sets[0]]['tagline']; rows = []
    for s in sets:
        for r in packs[s]['rounds']:
            a = r['a']; assert len(a) == 5 and sum(p for _, p in a) == 100
            assert all(a[i][1] >= a[i+1][1] for i in range(4)); assert r['id'] not in ids and r['q'] not in qs_all
            ids.add(r['id']); qs_all.add(r['q'])
            rows.append('        { id: ' + js(r['id']) + ', q: ' + js(r['q']) + ', a: [' + ', '.join('[' + js(t) + ', ' + str(p) + ']' for t, p in a) + '] }')
    out.append('    ' + js(key) + ': {\n      id: ' + js(key) + ', name: ' + js(name) + ', tag: ' + js(tag) + ', tagline: ' + js(tagline) + ', sets: [' + ', '.join(js(s) for s in sets) + '],\n      qs: [\n' + ',\n'.join(rows) + '\n      ]\n    }')
print('  const LIBRARY = {\n' + ',\n'.join(out) + '\n  };')
```
Each category's picker label lives in the host markup (`#packPick [data-pack]`), not in `LIBRARY`.

## Files Changed

### Source code
- `desi-feud.html`: host. Everything in "Where We Are". About 400 lines in v1 became 1,548.
- `player.html`: new. The player phone page.
- `server.mjs`: new. The zero-dependency relay.
- `package.json`: new. `"start": "node server.mjs"`, engines `node >=18`, no dependencies.

### Tests
- `tests/test_game.py`: data-driven from the library; 57 checks.
- `tests/test_layout.py`: route adapted to 5 rounds (r3 strikes/steal, r5).
- `tests/test_multiplayer.py`: new (104 checks; remote mode via `DESI_FEUD_BASE` and `DESI_FEUD_PIN`).
- `tests/test_reveal.py`, `test_player_sound.py`, `test_host_sound.py`, `test_skip.py`, `test_packs.py`, `test_all_packs.py`, `test_shuffle.py`: new.
- `tests/run_all.sh`: runs all ten in sequence and exits non-zero if any fails.

### Data & results
- `tests/fixtures/desi-feud-library-top5.json`: **the single source of question data** (7 sets, 105 questions).
- The deleted fixtures `desi-feud-family-v2.json`, `desi-feud-kids-au.json` and `desi-feud-after-dark.json` were superseded.
- Screenshots and mockups were written to the old container's scratchpad and **are gone**. The mockup builders were scratch-only too.

### Config / infrastructure
- `render.yaml`: Render blueprint (free web service, `node server.mjs`, `/healthz`, `HOST_PIN` `sync:false`).
- `DEPLOY.md`: Render guide; points to the Pi guide; Render is the backup.
- `deploy/pi/install.sh`, `deploy/pi/desi-feud.service`, `deploy/pi/update.sh`, `DEPLOY-PI.md`: Pi + Cloudflare Tunnel.
- `DESIGN.md`: landing page spec. `README.md`: overview and deploy pointers.
- `CLAUDE.md`: rules, test commands, and the decisions log (every entry from 2026-11-02 to 2026-11-07).

## User Feedback & Preferences (REQUIRED)

**Working style**
- Concise, action-oriented replies. He expects things to be **verified, not claimed**.
- He tests every merged change on his own iPhone and reports back, e.g. "it's live, ding and flip works" and "it's live, sounds work on silent".
- He typically replies in one word: "Merge", "merge", "Yes", "Approved". **Merging needs his explicit "merge" each time;** approval doesn't carry over to the next change.
- Visual changes: **"show me a mock up first before committing"**, "give me a interactive UI to review before commit", "Show me a mock up before commit and write test to ensure all passes". Send interactive HTML mockups and screenshots via `SendUserFile`.
- Process instructions: "Make sure you run the tests on new feature set", "Run both test suites before finishing", "update the how to play accordingly as well".
- **Ambiguity:** "No merge to render" meant "merge, so Render goes live". Ask when a reply could mean opposite things.

**Product direction, in his words**
- Phase 2 direction: "A player view that players can access from their own phone of the game showing the questions with hidden responses and sync when the response is revealed from host / A separate landing page … asking for Name and Join Team / player then get allocated to a one of the 2 teams / a buzzer button for the first question to decide which teams takes the round / show score and strikes on the player view / host to be able to adjust number of strikes to be either 2 or 3".
- "Game automatically starts when host logs in I need a manual start game on host page so all the players only see the first question after the game is started".
- "Randomise the questions set when game is restarted".
- Face-off: "As per family feud rules the buzzing contestants is also the two players (one from each team, so in this case the team nominates) and the host activates the buzzer for just the nominated contestants". Then "I just want buzzer on for just SuPar and Raj and host controls that". Then "let me choose the face off players first and the display the question to everyone when I tap buzzer on".
- "add skip question to move to next question by host if required. to random question"; for the skipped question: "move to a later round".
- Naming: "Change the name to Sushen's Desi Fued" (kept the spelling FEUD); "Change the eg name to SuPar".
- Landing: "Welcome to Sushen’s Desi fued with big bold and fireworks animations in background"; "make Sushen's slightly bigger and make Desi feud in the family feud styling" (with the Family Feud logo image).
- Skill rule: "Use the web-design skill … but CLAUDE.md wins: no Google Fonts, no Unsplash or other external images, everything stays in the single HTML file. Write DESIGN.md in English."
- Library: "Every question now has 5 answers totalling 100 … change the round to only be for 5 questions so round 3 & 5 are double points … family-v2 stays the default".
- Ding and Flip: "The 'Ding' and Flip: When a player or team gives a correct answer that matches one on the board".
- X-rated: "Add some x rated Questions for the a round" (chose: mix into After Dark, 15). Then "Add a new category x rated it’s hard to find in after dark 18+".

**Bug reports, with screenshots**
- "The top section on how to play get hidden and cannot scroll on a iPhone".
- "when a user joins and leaves it caches the join as <name> even when the input field is blank".
- "the sound effects for strike and correct answer does not work on player view"; "the sounds on host iphone is not playing" → "ok works now when the silent switch was turned off".

**Hosting**
- "can you deploy to my github.io page and run from there ??" → Render only.
- "I have a spare raspberry pi can I use that as a node server to host and render the game with live sync?" → server only, public via Cloudflare Tunnel at desifeud.sushenmathur.com, Pi 4/5, keep Render as the backup.

**Org rules that applied**
- Australian English in copy and docs; typographic punctuation.
- WorkPac branding is **not** applied (personal project).
- The `CLAUDE.md` hard rules (single HTML file, 44 px targets, 320 px, ledger undo, 650 ms guard, namespaced CSS, bump `S.v` on data or state change) are enforced and were followed throughout.

## Where We're Going

1. **Restore the tooling in this container:**
   ```
   pip install playwright==1.63.0
   export PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers
   ```
   Then run `tests/run_all.sh`, or the suites one by one, and confirm all are green on `dafa725`.
2. **Commit the library generator** (from Code / System Analysis) as `tools/gen_library.py`, ideally with a mode that rewrites the block in `desi-feud.html` itself. Point `CLAUDE.md`'s "regenerate the inline block" rule at it. Right now that rule refers to a script that doesn't exist in the repo.
3. **Check with Sushen:**
   - whether X-Rated works live (merged as #15; no confirmation yet)
   - whether he has set up the Raspberry Pi (`DEPLOY-PI.md`), and whether `sushenmathur.com` is on Cloudflare
   - whether Render has a `HOST_PIN` set
4. **Before party night:**
   - a real full game with about 6 phones on the actual Wi-Fi (never done; the tests used up to 4 browser contexts)
   - wake Render 2–3 min early, or use the Pi
5. Then follow Sushen's next requests. Pattern: mockup → approval → apply → tests → commit/push → PR + merge **only on his "merge"**. Use `gh api` REST, since the GitHub MCP is retired.

## Risks & Blockers

- **GitHub tooling changed:** the `mcp__github__*` tools are retired, and GraphQL is refused, so `gh pr create`/`merge` fail. Create and merge PRs with REST:
  ```
  gh api repos/sushenmathur/desifued/pulls -f head=… -f base=main -f title=… -f body=…
  gh api -X PUT repos/sushenmathur/desifued/pulls/{n}/merge -f merge_method=merge -f sha={head_sha}
  ```
  Untested in this new container. Check `gh auth status` first.
- **The container can't reach the live sites** (`desi-feud.onrender.com`, `desifeud.sushenmathur.com`): the proxy policy refuses them. Only Sushen can verify live; or ask him to allow the host in the environment's network settings.
- **The `web-design` skill isn't installed** in this container. Re-clone (and re-inspect) if a design task needs it; `CLAUDE.md` still overrides its CDN, font and image advice.
- **Render free tier sleeps** after about 15 min idle (a 30–60 s wake). The Pi avoids this, but isn't confirmed set up.
- **In-memory relay:** a server restart drops the player list. Players auto-rejoin and the host re-publishes, but a restart mid-buzz loses that buzz.
- **iOS Safari quirks** are the main source of real bugs: audio unlock, the silent switch, `100vh`, form restore. **Don't size overlays with `100vh`.**
- **Shell gotcha:** `pkill -f "<pattern>"` matches the tool's own shell command line and kills it (exit 144). Kill by PID, e.g. `kill $(cat pidfile)`, or with `fuser -k 8080/tcp`.
- **Each data or state change bumps `S.v`,** so Sushen's in-progress game resets on update. Avoid merging question changes mid-party.

## Open Questions

- Is X-Rated confirmed working live? (Sushen)
- Has the Raspberry Pi been set up, and is `sushenmathur.com` on Cloudflare? (Sushen)
- Is `HOST_PIN` set on the Render service? Without it, anyone with the link could control the host endpoints. (Sushen, Render dashboard)
- When is party night? It decides how much risk to take with further changes. (Sushen)
- Should the X-Rated category get more than 15 questions? Only 3 games before repeats. (Sushen)

## Quick Start for Next Session

```
# Context to restore
Read CLAUDE.md (rules + full decisions log) → this handoff → parent HANDOFF_desi-feud-host-game_2026-11-02.md (v1 background only).
Repo: sushenmathur/desifued, branch claude/admiring-wright-13ulxx == main @ dafa725. No open PRs.

# Key files / objects to look at first (not exhaustive — check adjacent ones too)
desi-feud.html → fresh(), deal(), publicView(), faceoffPending()/nominees(), A{} actions, render(), LOCKED
player.html → effects(), render() tiles + tileBase, sfx/fx, unlockAudio, landing() IIFE
server.mjs → api() routes, /api/buzz allowed-list, HOST_PIN
tests/fixtures/desi-feud-library-top5.json → the only question source
tests/test_multiplayer.py, tests/test_reveal.py → the live contract

# Evidence to reference
Last all-green run: game 57, layout clean, multiplayer 104, reveal 23, player_sound 17, host_sound 10, skip 22, packs 51, all_packs 22, shuffle 53.

# Verify current state
pip install playwright==1.63.0 && export PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers
bash tests/run_all.sh     # or each: python3 tests/test_<name>.py  (~6–8 min total)

# Next action
Re-create the library generator (Code / System Analysis) as tools/gen_library.py, prove it reproduces the current
LIBRARY block byte-for-byte (test_all_packs passes), commit it, then ask Sushen about X-Rated live / Pi / HOST_PIN.
```
