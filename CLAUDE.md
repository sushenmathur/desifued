# DESI FEUD

DESI FEUD is a host-controlled, Family Feud–style Indian party game. It runs from the host's iPhone for 6 players in person: TEAM MASALA vs TEAM TADKA, 15 rounds, with doubles in rounds 4, 8 and 12.

v1 is complete and tested. Start with `plans/handoffs/HANDOFF_desi-feud-host-game_2026-11-02.md`, then `plans/handoffs/PLAN_desi-feud-host-game_2026-11-02.md`.

## Hard rules (from the owner's brief)

- **One self-contained HTML file** (`desi-feud.html`). No backend, database, login, API, internet, CDN, web fonts or external libraries, unless Sushen explicitly relaxes this. Record any such decision below.
- The **host view always shows every answer and its points**. Never hide them behind a reveal. A player-facing view, if built, is a separate view.
- **One-handed phone use:**
  - works from 320 px wide up, with no horizontal scroll
  - every touch target is at least 44 px
  - no hover-dependent interactions
  - the bottom dock's big button always shows the next step
- **Undo** reverses the last scoring action in the current round only. Keep the ledger-derived state model (see the handoff). Don't switch to snapshot undo.
- **Keep the 650 ms dock tap-guard** (`dockLockUntil`). It stops a fast extra tap from hitting a button that just appeared.
- **Namespace any new CSS classes.** A `.final` class collision once turned the Round 15 badge into a full-screen overlay.
- If you change `ROUNDS` or the state shape, bump `KEY` (`desi-feud-v1`) or `S.v`.
- Use Australian English in UI copy and docs. Use typographic punctuation in visible text (’ “ ” …).

## Test before and after every change

```
pip install playwright && python -m playwright install chromium
python tests/test_game.py     # expect: FAILURES: none        (57 checks)
python tests/test_layout.py   # expect: LAYOUT FAILURES: none (320/375/390 px)
```

Run the two suites separately; each takes about 40–60 s. Screenshots are written to `$DESI_FEUD_SHOTS` (default `/tmp`).

## Owner

Sushen. He prefers concise, action-oriented updates and expects things to be verified, not just claimed.

## Decisions

- 2026-11-02: v1 shipped as a single offline HTML file, published as a claude.ai artifact.
- *(Add Phase 2 direction and sync choice here.)*
