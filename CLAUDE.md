# DESI FEUD

DESI FEUD is a host-controlled, Family Feud–style Indian party game. It runs from the host's iPhone for 6 players in person: TEAM MASALA vs TEAM TADKA. A game is 5 rounds, with double points in rounds 3 and 5 (round 5 is the final). Each question has 5 answers totalling 100.

v1 is complete and tested. Start with `plans/handoffs/HANDOFF_desi-feud-host-game_2026-11-02.md`, then `plans/handoffs/PLAN_desi-feud-host-game_2026-11-02.md`.

## Hard rules (from the owner's brief)

- **One self-contained HTML file** (`desi-feud.html`). No backend, database, login, API, internet, CDN, web fonts or external libraries, unless Sushen explicitly relaxes this. Record any such decision below.
- The **host view always shows every answer and its points**. Never hide them behind a reveal. A player-facing view, if built, is a separate view.
- **One-handed phone use:**
  - works from 320 px wide up, with no horizontal scroll
  - every touch target is at least 44 px
  - no hover-dependent interactions
  - the bottom dock's big button always shows the next step
- **Undo** reverses the last scoring action in the current round only. Undoing an answer also removes the strikes given after it. Keep the ledger-derived state model (see the handoff). Don't switch to snapshot undo.
- **Keep the 650 ms dock tap-guard** (`dockLockUntil`). It stops a fast extra tap from hitting a button that just appeared.
- **Namespace any new CSS classes.** A `.final` class collision once turned the Round 15 badge into a full-screen overlay.
- If you change the question data (`LIBRARY`) or the state shape, bump `KEY` (`desi-feud-v1`) or `S.v`. `LIBRARY` is generated from `tests/fixtures/desi-feud-library-top5.json`: edit the JSON, regenerate the inline block, and the tests read the same file (`test_all_packs.py` fails if they differ).
- Use Australian English in UI copy and docs. Use typographic punctuation in visible text (’ “ ” …).

## Test before and after every change

```
pip install playwright && python -m playwright install chromium
python tests/test_game.py     # expect: FAILURES: none        (57 checks)
python tests/test_layout.py   # expect: LAYOUT FAILURES: none (320/375/390 px)
```

Multiplayer: `python tests/test_multiplayer.py` (starts `node server.mjs` itself; about 60 s). `tests/test_shuffle.py` covers question dealing, `tests/test_packs.py` the category picker, `tests/test_all_packs.py` checks the inline library against the fixture and plays all 105 questions (6 games each for Family, Kids and After Dark, 3 for X-Rated), `tests/test_skip.py` covers SKIP QUESTION, `tests/test_player_sound.py` the player-phone sounds, `tests/test_host_sound.py` the host-phone sounds and `tests/test_reveal.py` the Ding and Flip reveal. `tests/test_tv.py` the TV view (`pip install opencv-python-headless` for its QR scan check). `tests/test_reconnect.py` the players' and host's phones reconnecting. `tests/test_faceoff.py` face-off scoring. `tests/run_all.sh` runs all thirteen. The tests read expected questions and points from `tests/fixtures/desi-feud-library-top5.json`, so they don't hard-code pack content.
The two host suites test offline play (`file://`). Served live, the host opens in the waiting room, so their live-mode coverage (incl. host 44 px targets in the waiting room) now lives in `test_multiplayer.py`.
Cloud containers: pin Python Playwright to the version of the pre-installed browsers (`pip install playwright==1.63.0`) instead of running `playwright install`.

Run the suites separately; each takes about 40–60 s. Screenshots are written to `$DESI_FEUD_SHOTS` (default `/tmp`).

## Owner

Sushen. He prefers concise, action-oriented updates and expects things to be verified, not just claimed.

## Decisions

- 2026-11-02: v1 shipped as a single offline HTML file, published as a claude.ai artifact.
- 2026-11-02 (Phase 2, Sushen): **Direction = multiplayer player view on each player's own phone**, not a TV board.
  - Landing page asks for a name; JOIN auto-balances the player into the smaller team. The host sees the player list and can move or remove players.
  - Player view shows the question with **hidden answers** that flip when the host taps them, plus scores and strikes.
  - **Face-off buzzer at the start of every round**: the first buzz sets the playing team; the host can still override with SWITCH.
  - **Strikes per round configurable by the host: 2 or 3** (default 3). This relaxes the fixed "3 strikes" rule at Sushen's request.
- 2026-11-02 (Phase 2, Sushen): **Sync = zero-dependency Node relay deployed to a free cloud host** (Render/Fly/Railway). This **relaxes "no backend / no internet"** for multiplayer only.
  - The host page stays authoritative (ledger in localStorage) and still works fully offline from `file://` with no server.
  - Players get a separate `player.html` that never receives unrevealed answers (the host sends a sanitised public view), so view-source can't leak answers.
  - Optional `HOST_PIN` env var protects host-only endpoints on a public URL.
- 2026-11-02 (Sushen): **Hosting = Render free web service only** (`render.yaml`, see `DEPLOY.md`). GitHub Pages was considered and rejected: it can't run the relay, and the repo is private.
  - Single instance only: game state lives in memory, and the host page re-sends it after a restart.
- 2026-11-02 (Sushen): **Manual START GAME (waiting room)** for live games. The host opens in a waiting room (dock = ▶ START GAME, banner lists who's in each team); scoring and round controls are locked, and players see only "waiting" plus the team lists, with no question, tiles or buzzer, until the host starts. Starting with an empty team asks to confirm. RESTART / PLAY AGAIN go back to the waiting room. Offline (`file://`) play never waits. State is now `v: 3` (`started`); v1/v2 saves migrate.
- 2026-11-02 (Sushen): **Shuffle questions on RESTART / PLAY AGAIN.** The first game uses the brief's order; each new game gets a fresh random order of all 15 (never the same as the last). Doubles stay at rounds 4, 8, 12 and the 🏆 final at 15, by position, whichever question lands there. `S.order` maps round → `ROUNDS` index; state `v: 4` (v3 saves migrate to the original order). Tested by `tests/test_shuffle.py`.
- 2026-11-02 (Sushen): **Second question pack: After Dark 18+** (`tests/fixtures/desi-feud-after-dark.json`, inlined into `desi-feud.html` as `AFTER_DARK`; still one self-contained file). Original stays the default. An inline pack picker (not a modal, so it never blocks play) shows on first load, after RESTART GAME and after PLAY AGAIN, and hides after the first answer, strike, adjustment or round change. Choosing a different pack starts a fresh game. `S.pack` holds the pack id; state is `v: 5` and **older saves are not loaded** (Sushen's call, replacing the v1–v4 migrations). An "18+" tag shows beside "SUSHEN’S" in the host header (and on players' phones) while After Dark is active, and the tagline switches to the pack's. Doubles and the final come from each pack's own data (4, 8, 12 and 15 in both). Tested by `tests/test_packs.py`.
- 2026-11-02 (Sushen): **Packs are now Family (default), Kids (6–10), After Dark 18+**, in that picker order. The original 15-round set was removed from the game, because players saw it during testing; Family (`family-v2`) replaces it. Kids (`kids-au`) is for Australian kids aged 6–10. The header shows each pack's own tagline, and the red pill is "18+" for After Dark only. All pack data is inlined (still one file), and `S.v` is now 6, so older saves don't load. `test_game.py` keeps all 57 behaviour checks but reads its expected values from the Family pack data.
- 2026-11-02 (Sushen): **Face-off follows Family Feud rules.** Each round, each team nominates ONE player. The host's Face-off card pre-selects one per team, rotating by round; the host taps a name to change it, then taps the dock's ⚡ BUZZER ON. Only those two phones get a BUZZ! button, and `server.mjs` rejects buzzes from anyone else (`buzz.allowed`). The host can turn the buzzer off or re-open it for the same two. State is `v: 7` (`rs.face`, `rs.live`).
- 2026-11-02 (Sushen): **Festive player landing page**: "Welcome to SUSHEN’S DESI FEUD" in big type, with canvas fireworks behind it. The fireworks stop on join, pause when the phone is hidden, and show as still bursts under reduced motion. The name placeholder is "e.g. SuPar". A 📜 How to play pop-up appears on the landing page and in the game view; its strikes line follows the host's 2/3 setting. Player-page classes are namespaced (`.fw-*`, `.rl-*`, `.bzface-*`); a `.me` clash with the header once squeezed the face-off card.
- 2026-11-02 (Sushen): **The question is revealed by BUZZER ON.** During a pending face-off, players see the board and the face-off card but no question text; the public view sends `q: ''` and `qHidden: true`. Tapping ⚡ BUZZER ON shows the question to every player at once and switches on BUZZ! for the two nominees only. If the host skips the face-off (answer or strike first), the question shows straight away. The host always sees it. State is `v: 8` (`rs.shown`).
- 2026-11-03 (Sushen): **⤼ SKIP QUESTION (host).** Swaps the current round's question with a random unplayed round's question (no answers or strikes there), preferring later rounds. Nothing is lost or repeated, and doubles and the final stay by round position. A confirm sheet comes first. It's blocked while the round has answers (undo first), and resets the round's strikes, steal state and face-off, so live players get the question hidden again until BUZZER ON. The state shape is unchanged (only `S.order` is reordered). Tested by `tests/test_skip.py`.
- 2026-11-03 (Sushen): **Sound effects on players' phones.** Players now hear the host's sounds: ding for a correct answer, buzzer for a strike, fanfare for a steal, fail for a failed steal, and the win tune at the final. iOS blocks web audio until a tap, so any tap unlocks it. A "🔇 Tap here to turn on game sounds" chip shows while audio is locked (e.g. after a reload or lock screen), and there's a per-phone 🔊 Sound on/off switch (`localStorage['desi-feud-sound']`). `navigator.audioSession.type = 'playback'` is set on players' phones only, so sounds play with the silent switch on. Effects (sound, ❌ flash, tile flip, score bump) fire once per host update in `effects()`, not on every re-render, so a player joining no longer replays them. Tested by `tests/test_player_sound.py` (Chromium with autoplay locked until a tap).
- 2026-11-03 (Sushen): **Host sounds play with the silent switch on.** This reverses the v1 choice to respect the silent switch: Sushen found host sounds silent because his iPhone was on silent. The host now sets `navigator.audioSession.type = 'playback'` on the first tap. Trade-off: music playing from the host phone itself pauses when a sound plays, so play party music from another device. Audio is also resumed from iOS's 'interrupted' state (after the phone sleeps), not just 'suspended', on every tap. Tested by `tests/test_host_sound.py`.
- 2026-11-03 (Sushen): **Player landing redesign — Family Feud styling**, designed with the `web-design` skill; the spec is in **`DESIGN.md`**. "Welcome to" sits above a blue oval with a gold rim and chasing bulbs, holding a bigger "SUSHEN’S" and **DESI / FEUD** in bevelled gold serif. The D and F are bigger, the words arch, and the font is Georgia Bold (built into iPhones). Below that: MASALA vs TADKA cards that collide at a VS badge, a typewriter tagline, and a join card with a spotlight border. The JOIN label personalises ("JOIN AS SUPAR ▶") and bursts sparks on tap, and tapping the 🪔 diya fires fireworks as an easter egg. **CLAUDE.md beat the skill:** no Google Fonts or web fonts, no Unsplash or external images, no GSAP or CDN, and everything stays inline. Colours come from tokens (`--ff-*` added). Reduced motion shows the final state at once. The slide-in is clipped so the page never scrolls sideways. Tested in `test_multiplayer.py`, including a check that the player page makes no requests outside the game server.
- 2026-11-03 (bug, Sushen's iPhone): **Rules pop-up cut off at the top and wouldn't scroll.** The sheet used `max-height: 100vh - 24px`, and on iPhone Safari 100vh is taller than the visible area, so the top went under the address bar and the sheet never became scrollable. Fix: `max-height: 100%` of the overlay, which is pinned to the visible screen (`inset: 0`), plus a safe-area top inset and `overscroll-behavior: contain`. **Don't size overlays with `100vh` on this project.** Regression test in `test_multiplayer.py` imitates a 120 px Safari toolbar; the old CSS put the sheet's top 94 px off-screen.
- 2026-11-03 (bug, Sushen): **Stale "JOIN AS <name>" after leaving.** "Not you? Leave the game" cleared the name box in code, which fires no `input` event, so the JOIN label kept the old name. Display only: an empty submit still asked for a name. Fix: one `syncJoinLabel()` keeps the label in step with the box, called on typing, from `showJoin()` (Leave, kick, rejoin pre-fill) and on `pageshow` (Safari's back/forward form restore). Regression checks in `test_multiplayer.py`. The iPhone-toolbar rules check now waits for the sheet's slide-up animation before measuring; it flaked once mid-animation.
- 2026-11-03 (Sushen): **Question library (top 5) and 5-round games.** `tests/fixtures/desi-feud-library-top5.json` replaces the family-v2, kids-au and after-dark files and the expansion file; those fixtures are deleted. Every question has 5 answers totalling 100. The library is inlined as `LIBRARY` (still one file) with 3 categories: Family, Kids (6–10) and After Dark 18+. Each category has two 15-question sets (30 questions), keyed by its first set's id, so `family-v2` stays the default.
  - **A game is 5 rounds.** Rounds 3 and 5 are double, and round 5 is the final (badge "🏆 FINAL ROUND · 🔥 DOUBLE POINTS"). Doubles and the final go by round position; the library's old 4/8/12/15 markers are ignored.
  - **Dealing:** the first game in a category plays its first set's questions 1–5 in order. RESTART and PLAY AGAIN deal 5 random questions from the category, never from the previous game, and with no repeats until all 30 have been used (`S.seen`).
  - **SKIP QUESTION** now swaps in a random category question that isn't in this game (unseen first). The skipped one goes back into the library.
  - State is `S.qids` (5 question ids) plus `S.seen`, and `S.v` is 9, so older 7-answer saves don't load. How to play now says five answers, doubles on rounds 3 and 5, and round 5 as the final.
- 2026-11-03 (Sushen, mockup approved): **"Ding and Flip" answer reveal on players' phones.** Each answer is a two-sided Family Feud board panel: the front is a blue panel with a gold-rimmed number oval, the back is the answer and its points.
  - A correct answer flips the panel on its X axis (`dfFlip`, with a slight overshoot), and a bright bell `ding` plays about 280 ms in (mid-turn). Then a gold shine sweeps across and the points pop.
  - A steal flips with the steal fanfare. Undo flips the panel back (`dfUnflip`). At round end, unfound answers flip open one by one (0.18 s apart) as NOT FOUND, with no ding.
  - Reduced motion: no flip, but the answer still opens and dings.
  - Only panels that changed are redrawn (`tileBase`), so a flip in progress isn't cut short by another update.
  - The host page is unchanged. Players' phones still never receive unrevealed answers.
  - Sounds go through `sfx(name)`, which also fires a `desifeud:sfx` page event used by the tests. Classes are namespaced `.df-*`.
  - Tested by `tests/test_reveal.py` (fails on the old page); `test_player_sound.py` now expects the bell.
- 2026-11-04 (Sushen; **planned, not set up yet: see the 2026-12-26 hosting note**): **Main server = Raspberry Pi 4/5 behind a Cloudflare Tunnel at https://desifeud.sushenmathur.com; Render stays as the backup** (same `main` branch). No game code changes; see `DEPLOY-PI.md`.
  - `deploy/pi/install.sh` (re-runnable) installs Node 22, a locked-down `desifeud` user and `deploy/pi/desi-feud.service`.
  - Settings live in `/etc/desi-feud.env`: `HOST=127.0.0.1`, so only the tunnel can reach the server; `PORT=8080`; and `HOST_PIN`, which is **mandatory on the public URL** (random 6 digits if not given, kept on re-runs).
  - `deploy/pi/update.sh` pulls `main` and restarts the server.
  - Cloudflare: Rocket Loader off, since it rewrites the in-page scripts. SSE survives the tunnel because of the 20 s ping.
  - Verified by running the server with the Pi's exact env (loopback only and PIN set) and the full `test_multiplayer.py` in remote mode (`DESI_FEUD_BASE`, `DESI_FEUD_PIN`).
- 2026-11-07 (Sushen): **X-rated questions mixed into After Dark.** A third 18+ set, `after-dark-x`: 15 questions in the library fixture and inlined in `LIBRARY`. After Dark now deals from 45 questions (after-dark, after-dark-2, after-dark-x), and its first game is still after-dark questions 1–5.
  - Content: openly sexual party humour, not graphic. Consenting adults only, and no real people.
  - The picker subtitle now reads "Cheeky, 90s & X-rated · adults only". `S.v` is 10 (question data changed).
  - `test_all_packs.py` plays every question (9 After Dark games).
- 2026-11-07 (Sushen): **X-Rated is its own category** (the questions were hard to find mixed into After Dark). Picker order: Family, Kids (6–10), After Dark 18+, X-Rated 18+.
  - X-Rated is the `after-dark-x` set (15 questions; fixture category "X-Rated", tagline "Survey Says… Strictly X-Rated Edition!").
  - The first X-Rated game plays its questions 1–5 in order, then 3 games before repeats.
  - After Dark is back to its 30 cheeky questions, with the subtitle "Cheeky + 90s · adults only".
  - `S.v` is 11.
- 2026-12-26 (Sushen): **TV view at `/tv`** (`tv.html`), modelled on the TV page in his party-room repo. This adds a shared screen next to the players' phones; it doesn't replace them.
  - Display only: it connects as `role=tv`, is never counted as a player, and gets the same sanitised public view as the phones, so it never receives unrevealed answers or a question hidden before BUZZER ON.
  - Lobby: QR code, join address and teams. Game: question, Ding and Flip panels, scores, strikes, buzz winner, and a small join code for latecomers. Then the final. The host's Players panel shows the address.
  - The QR code is made in the page (`qrMatrix`: byte mode, level M, versions 1–6, up to 106 characters), so there's still no library.
  - Every size scales from `--u` (1/100 of a 16:9 screen's width, set in script). Avoid the newest CSS and JS here (`inset`, flex `gap`, `?.`): TV browsers lag behind.
  - Sounds play from the TV after one press of OK or a click (browser rule). Phones keep their own sounds.
  - It recovers unattended: it reopens after an error page (e.g. the tunnel's 502), or if the server's 20 s `ping` event stops for 50 s.
  - **Leak fixed on the way (host page):** a host reload or server restart during a pending face-off sent the hidden question to every screen, because the player list was briefly empty. The host now waits for the first player list before publishing (`NET.roster`), and keeps the question hidden for up to 10 s while phones rejoin (`NET.regroup`).
  - `S.v` is unchanged (no state or question changes). Tested by `tests/test_tv.py`.
- 2026-12-26 (Sushen): **Players' phones reconnect by themselves**, using the same rules as the TV: reopen 2–3 s after an error page (e.g. the tunnel's 502), or when the server's 20 s `ping` event (now sent to players too) stops for 50 s. They keep their name and team. Players who left or were removed aren't reconnected. Before this, a phone could sit on RECONNECTING until it was locked and unlocked or reloaded. Tested by `tests/test_reconnect.py`.
- 2026-12-26 (Sushen): **The host page reconnects by itself too** (`listen()`), with the same rules as the players' phones and the TV. The server's `ping` event now goes to everyone. If a host update fails to reach the server, the latest view is sent again every 3 s until it does. Tested by `tests/test_reconnect.py`.
- 2026-12-26 (Sushen): **Hosting right now = Render** (https://desi-feud.onrender.com), deployed from `main`. The Raspberry Pi and https://desifeud.sushenmathur.com are not set up yet, so give Render addresses and steps. Update this note when the Pi goes live.
- 2026-12-26 (Sushen): **The better face-off answer takes both teams' face-off points.** Before, each team kept its own answer's points after a SWITCH.
  - The face-off is the round's first answer plus the other team's reply straight after a SWITCH. If the reply ranks higher, the first team's points move to the replying team, which plays on. A lower or wrong reply moves nothing, and nor does any later switch.
  - The winning ledger entry carries the moved points as `e.fo` (like a steal's `bank`), so undo gives them back. `S.v` is 12, so older saves don't load.
  - Tested by `tests/test_faceoff.py`.
- 2026-12-26 (Sushen): **The face-off winner always gets both answers' points, as on the show.** This replaces "a lower reply moves nothing" in the note above.
  - A lower reply now scores for the first team, and play goes back to it by itself. The ledger entry keeps who gave it as `e.by`, so undo hands the reply back.
  - A number 1 answer wins the face-off outright, so a SWITCH after it isn't treated as a face-off reply. A wrong reply is still a normal strike, with no automatic switch.
  - Kept different from the show on purpose: points score straight away, and a team that passes keeps its face-off points. `S.v` is 13.
- 2026-12-26 (Sushen): **A wrong face-off reply isn't a strike.** This replaces "a wrong reply is still a normal strike" in the note above.
  - After a SWITCH in the face-off, the dock's big button reads "❌ WRONG · MASALA plays on" instead of STRIKE. It buzzes and flashes ❌ everywhere, adds no strike and gives play back to the first team.
  - It's a zero-point ledger entry (`foMiss`), so undo hands the reply back. `foReply()` is the one place that decides whether a face-off reply is due. The dock tap-guard covers the WRONG → STRIKE change. `S.v` is 14.
  - Still a normal strike: a wrong answer before anything has been found, or after a number 1 answer.
- 2026-12-26 (Sushen): **Undoing an answer also removes the strikes given after it.** Before, a leftover strike stayed behind and made the next face-off reply show STRIKE instead of WRONG (found in a live bot game).
  - Each `answer` and `foMiss` ledger entry keeps the strike count at that moment (`e.sx`), and undo goes back to it. Earlier strikes stay. Taking strikes off (RESET, or tapping one) lowers `sx` to match (`capSx()`).
  - If those strikes had led to a steal in progress, the steal ends and play returns to the first team. Undoing a steal result or a manual points change leaves strikes alone. `S.v` is 15.
