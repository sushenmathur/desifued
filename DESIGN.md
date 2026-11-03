# DESIGN.md — Player landing page (`player.html` → `#joinView`)

Design spec for the screen a guest sees when they open the game link on their phone. Written with the `web-design` skill workflow. **`CLAUDE.md` overrides the skill wherever they conflict:**

- no Google Fonts or web fonts (system stacks only)
- no Unsplash or other external images (inline SVG and CSS only)
- no CDN, GSAP or other libraries (hand-written CSS and canvas)
- everything stays inline in `player.html`

Each conflict is marked **[CLAUDE.md wins]** below.

---

## 1. Visual Theme & Atmosphere

**Direction: "Diwali Night Game Show".** It mixes the skill's *Playful Creative* seed (motion, big radii, bold display type, emoji allowed) with DESI FEUD's own colours from the brief (deep navy, saffron, gold, white, Indian touches).

- **Mood keywords:** festive, game-show marquee, warm night sky, cheeky, two-team rivalry.
- **One-liner:** *"Walking onto a Bollywood game-show stage on Diwali night: the marquee lights are chasing, fireworks are going off, and two teams are squaring up."*
- **Audience:** six adults at a house party, on their own phones, in a dim room, one hand free. The screen must invite them in within 3 seconds and get a name typed in within 10.

## 2. Color Palette & Roles

All colours are CSS variables on `:root`. Code uses `var(--…)` only, and RGB helpers exist for `rgba()`.

```css
:root{
  /* Night stage */
  --bg:#060b24;            --bg-rgb:6,11,36;        /* page */
  --bg2:#0b1438;                                      /* input wells */
  --card:#0f1a48;          --card-rgb:15,26,72;      /* card base */
  --card2:#16235c;         --card2-rgb:22,35,92;     /* card top */
  /* Brand */
  --saffron:#ff8f1f;       --saffron-rgb:255,143,31; /* TEAM MASALA, primary CTA */
  --saffron2:#ff6a00;
  --gold:#f5c542;          --gold-rgb:245,197,66;    /* marquee bulbs, headings */
  --gold2:#ffe08a;         --gold2-rgb:255,224,138;
  --pink:#ff4fa3;          --pink-rgb:255,79,163;    /* TEAM TADKA */
  --pink2:#d4157a;
  --green:#22c06a;                                    /* India green accents */
  --text:#ffffff;          --muted:#b3bde6;           /* body / secondary */
  --ink:#1d0e00;                                      /* dark text on saffron */
  --danger-text:#ff9a9a;                              /* form errors */
  --placeholder:#6f7aa8;
  /* Family Feud-style title (owner request, 2026-11-03) */
  --ff-blue1:#4cc3ff; --ff-blue2:#1a63d6; --ff-blue3:#0a2a78;   /* oval: light centre → deep edge */
  --ff-gold1:#fff7c2; --ff-gold2:#ffd84a; --ff-gold3:#f5a300; --ff-gold4:#d46a00; /* bevelled gold letters + rim */
  --ff-edge:#5a2200;                                              /* letter outline, rim outline, extrusion */
  --line:rgba(245,197,66,.20); --line-strong:rgba(245,197,66,.55);
}
```

| Role | Token | Notes |
|---|---|---|
| Page background | `--bg` | Plus two drifting aurora glows (saffron and pink) and the fireworks canvas. |
| Primary CTA | `--saffron` → `--saffron2` gradient, `--ink` text | JOIN only. One saffron CTA per screen. |
| Title oval | `--ff-blue1..3` fill, `--ff-gold1..4` rim, `--ff-edge` outline | Family Feud-style logo plate. |
| Title letters | `--ff-gold1..4` vertical gradient, `--ff-edge` outline | Bevelled gold serif. |
| Marquee bulbs | `--ff-gold1` / `--ff-gold3` | Chase animation just inside the oval rim. |
| Team MASALA | `--saffron` | Left team card. |
| Team TADKA | `--pink` | Right team card. |
| Error | `--danger-text` | Under the JOIN button. |

**Rules**
- All colours come from `var(--…)`. No new hard-coded hex values in landing CSS.
- Saffron is the only filled-button colour on this screen. Pink appears only as TADKA.
- Contrast: body text ≥ 4.5 : 1 on `--bg` (`--muted` on `--bg` ≈ 9.6 : 1); CTA `--ink` on saffron ≈ 9 : 1.

## 3. Typography Rules

**[CLAUDE.md wins]** The skill's Google Fonts `@import` is replaced by the game's system stacks. Nothing is downloaded.

```css
--display:"Avenir Next Condensed","AvenirNextCondensed-Heavy","Futura","Roboto Condensed","Arial Narrow",system-ui,sans-serif;
--body:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
--serif:"Georgia","Times New Roman","Liberation Serif","DejaVu Serif",serif;   /* title only: Georgia Bold ships on iPhone */
```

| Role | Font | Size | Weight | Line height | Letter spacing |
|---|---|---|---|---|---|
| Hero H1 "DESI / FEUD" | `--serif` | `clamp(50px, 15.5vw, 80px)`, first letters D and F at 1.2em (44 px floor on short screens) | 900 | 0.92 | 0 |
| Hero eyebrow "Welcome to" | `--display`, italic | `clamp(22px, 7vw, 32px)` | 800 | 1 | 0.04em |
| Owner line "SUSHEN’S" (inside the oval, bigger per owner) | `--serif` | `clamp(20px, 6.4vw, 28px)` | 900 | 1 | 0.2em |
| Section H2 "Join the game" | `--display` | 26px | 800 | 1.1 | 0.01em |
| Team card name | `--display` | 17px | 800 | 1 | 0.06em |
| Body | `--body` | 14–16px | 400–700 | 1.4 | — |
| Label "YOUR NAME" | `--body` | 13px | 800 | 1 | 0.05em |
| Input | `--body` | 20px (≥ 16 px stops iOS zoom) | 700 | — | — |

- Headings are always weight 800. Body text is never under 13 px.
- **NEVER use:** any web font, Google Fonts, Comic Sans, or a cursive/handwritten font **[CLAUDE.md wins: the skill's Caveat accent is dropped]**.
- **Text decoration (owner override):** Sushen asked for the title "in the Family Feud styling", which **overrides the skill's "no shadow on a gradient" rule** for the H1. Each letter gets:
  - a vertical **gold gradient** (`--ff-gold1 → --ff-gold4`) with a looping shine sweep
  - a **dark outline** (`-webkit-text-stroke .035em var(--ff-edge)`)
  - a solid **extrusion** plus a soft drop shadow on the title block (`filter: drop-shadow`)
  - a slight **arch**: outer letters dip and tilt outward, using `translate`/`rotate` so they combine with the entrance animation

  The words stack as **DESI / FEUD** on a blue oval with a gold rim. "SUSHEN’S" is cream with a dark edge. The H2 stays solid gold with no decoration.
- The title serif is Georgia Bold, the closest heavy classic serif built into iPhones, since **[CLAUDE.md wins]** rules out the logo's own typeface or any web font.

## 4. Component Stylings

### Primary button — JOIN TEAM (`#jbtn`)
```css
.jbtn{min-height:62px;border-radius:18px;border:0;background:linear-gradient(180deg,var(--gold2) -40%,var(--saffron) 45%,var(--saffron2));color:var(--ink);font:800 24px var(--display);letter-spacing:.04em;box-shadow:0 10px 30px -10px rgba(var(--saffron-rgb),.9),inset 0 1px 0 rgba(255,255,255,.45)}
.jbtn:hover{filter:brightness(1.06)}                                   /* hover (pointer devices) */
.jbtn:active{transform:translateY(2px) scale(.99);filter:brightness(.92)} /* pressed */
.jbtn:focus-visible{outline:3px solid var(--gold);outline-offset:3px}  /* keyboard focus */
.jbtn:disabled{opacity:.5;cursor:default}                             /* while joining */
```
- The label is personalised as the player types: **"JOIN AS SUPAR ▶"**. Empty input shows "JOIN TEAM ▶".
- On tap, a spark burst fires from the button on the fireworks canvas.

### Join card (`.jcard`)
- Translucent stage card: `linear-gradient(rgba(--card2-rgb,.9), rgba(--card-rgb,.94))`, radius 22 px, 1 px `--line-strong` border, `backdrop-filter: blur(6px)` (≤ 14 px rule).
- **Spotlight border:** a radial glow at `--mx/--my` follows the finger or pointer, throttled with rAF. Default: glow centred at the top. Hover/active: the glow follows. Focus-within: gold ring `0 0 0 2px rgba(--gold-rgb,.6)`.

### Text input (`#jname`)
- Default: 56 px tall, radius 14, `--bg2` fill, 1.5 px `--line-strong` border.
- Hover: border `--gold`. Focus: border `--gold` plus 3 px gold outline. Invalid (empty submit): border `--danger-text` and a shake.
- Disabled: not used.

### Team VS strip (`.lp-vs`)
- Two pill cards, **MASALA** (inline-SVG chilli, saffron) and **TADKA** (inline-SVG sizzling tadka pan, pink), with a round **VS** badge between them. Decorative only (`aria-hidden`).
- Entrance: the cards slide in from the left and right edges and meet with a one-off spark at the badge.

### Title oval (`.lp-oval`), Family Feud style
- An ellipse (`border-radius: 50%`), with:
  - a radial blue fill (`--ff-blue1` centre → `--ff-blue3` edge)
  - a 6 px gold gradient rim plus a 3 px `--ff-edge` outline
  - a deep drop shadow, and an inner shade at the bottom
- Two dotted rings of bulbs just inside the rim alternate for a "chasing lights" effect.
- The 🪔 diya easter egg is a 48 px round badge overlapping the bottom of the rim.
- Inspired by the look of the TV show's logo, not a copy of it: the wording is DESI FEUD and nothing is taken from the original artwork.

### Links — 📜 How to play (`.rl-link`)
- 44 px pill. Hover: `--card2` fill. Focus: gold outline. Opens the existing rules pop-up.

### Tags / badges
- The **VS** badge: 44 × 44 circle, gold gradient, `--ink` text.

### Easter egg (the skill's "巧思" clever-detail point)
- Tapping the **🪔 diya** under the title sets off a firework burst from that spot, and the diya flickers. Unannounced; a nice surprise for whoever finds it.

## 5. Layout Principles

- Single screen, mobile first. Max content width **480 px**, side gutter **16 px**.
- Vertical rhythm, top to bottom: toran → marquee title block → VS strip → tagline → join card → How to play.
- Gaps: 16 px (14 px when `max-height:700px`). Card padding 18 / 16 px.
- **Hard requirement:** the JOIN button is visible without scrolling on a **320 × 568** phone.
- `min-height: 100dvh` column, centred vertically when there's spare height.

## 6. Depth & Elevation

| Level | Treatment | Use |
|---|---|---|
| Flat | none | Tagline, labels |
| Subtle | `0 0 0 1px var(--line)` | VS team pills |
| Elevated | `0 18px 50px -18px rgba(0,0,0,.8)` | Join card |
| Glow | `0 10px 30px -10px rgba(--saffron-rgb,.9)` | JOIN CTA |
| Light | fireworks canvas, `lighter` blending, behind content (z 0) | Background |

## 7. Animation & Interaction

**Level: L2 (single-screen adaptation).** There is no scrolling story on a one-screen form, so the skill's "scroll reveal / nav change / parallax" items are adapted to load-time choreography and touch feedback.

### Dependencies
- **[CLAUDE.md wins]** None. No GSAP, Lenis or vue-bits/reactbits source. The effects are hand-written CSS keyframes and the existing canvas fireworks, inspired by the skill's motion-library categories.

### The six signature effects (skill red line, L2)
| Category | Effect | Where |
|---|---|---|
| Text — Hero H1 | Letter-by-letter drop with bounce, then a looping shine sweep | "DESI FEUD" |
| Text — Section H2 | Clip-path wipe reveal | "Join the game" |
| Text — Body/label | Typewriter with caret | Tagline "Survey Says… Let the games begin!" |
| Element | Spark burst on tap and personalised label | JOIN button |
| Component | Team cards slide in and collide at the VS badge with a spark | VS strip |
| Background | Chasing marquee bulbs, two drifting aurora glows, canvas fireworks | Title frame and page |

### The skill's three "wow moments", adapted to one screen
1. **Hero:** title letters drop in inside chasing marquee lights while the first firework bursts behind them.
2. **"First scroll" hook:** the MASALA ⚡ TADKA collision directly under the title, which signals that you're about to pick a side.
3. **Showcase:** the join card's spotlight border follows your finger.

### Entrance timeline (load, about 1.6 s total, runs once)
`0 ms` eyebrow rises → `120 ms` owner line → `200–700 ms` H1 letters drop (40 ms stagger) → `700 ms` team cards slide in, collision spark at `1050 ms` → `900 ms` typewriter starts (about 35 ms/char) → `1100 ms` card rises and H2 wipes.

### Hover & focus states
- Every interactive element (input, JOIN, How to play, diya easter egg) has a hover, `:active` and `:focus-visible` gold outline. Hover never carries meaning, since this is a touch device.

### Performance (skill's "smooth" red line)
- No `filter: blur()` on moving elements. Aurora glows are radial gradients moved with `transform` only.
- The fireworks canvas pauses when the tab is hidden and **stops once the player joins**. Spotlight pointer tracking is rAF-throttled.
- `backdrop-filter` ≤ 6 px, on the card only.

### Reduced motion
`@media (prefers-reduced-motion: reduce)`: everything appears in its final state. No letter drop, typewriter (text shown complete), marquee chase, aurora drift or slide-in. The fireworks show as still bursts (existing behaviour).

## 8. Do's and Don'ts

### Do
- Keep JOIN visible on the first screen at 320 × 568.
- Use `var(--…)` tokens for every colour in landing CSS.
- Keep team colours consistent with the game: MASALA saffron, TADKA pink.
- Keep all touch targets ≥ 44 × 44 px and the input font ≥ 16 px (no iOS zoom).
- Give every animation a reduced-motion fallback and stop all landing motion after join.
- Keep the existing IDs (`#joinForm`, `#jname`, `#jbtn`, `#jerr`, `#fw`, `[data-rules]`) so the game logic and tests keep working.

### Don't
- ❌ Load Google Fonts or any web font **[CLAUDE.md]**.
- ❌ Use Unsplash, stock photos or any external image URL **[CLAUDE.md]**.
- ❌ Add GSAP, Lenis, React or any CDN script **[CLAUDE.md]**.
- ❌ Hard-code new hex colours in landing CSS.
- ❌ Animate `filter: blur()` or use `backdrop-filter` over 14 px.
- ❌ Hide the name field or JOIN behind any animation. The form must be usable even if JS fails.
- ❌ Use more than one filled CTA on the screen.
- ❌ Stack text-shadow on the gradient H1.
- ❌ Use custom cursors or hover-only meaning.
- ❌ Let the fireworks keep running after the player has joined.

## 9. Responsive Behavior

| Name | Width / height | Key changes |
|---|---|---|
| Small phone | 320 × 568 | Title 44 px floor, tighter oval padding, card description hidden, gaps 12 px |
| Phone | 360–430 wide | Default design: title wraps "DESI / FEUD" on narrow widths, full card copy |
| Tablet / desktop | ≥ 600 px | Content capped at 480 px and centred; fireworks fill the whole viewport |

- Touch targets ≥ 44 × 44 px everywhere, and no horizontal scroll from 320 px up.
- Landscape phones: content scrolls normally and the card stays in the 480 px column.
- Safe areas: `env(safe-area-inset-*)` padding is inherited from the page root.
