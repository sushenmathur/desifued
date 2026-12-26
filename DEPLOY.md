# Deploying DESI FEUD to Render (free)

> The main server is now a Raspberry Pi at https://desifeud.sushenmathur.com; see [DEPLOY-PI.md](DEPLOY-PI.md). Render stays deployed as the **backup** (https://desi-feud.onrender.com).

One Render web service runs `server.mjs`, which serves every page and keeps every phone in sync.
No dependencies and no build step.

## One-off setup (about 5 minutes)

1. Sign in at https://render.com with your GitHub account. Give Render access to `sushenmathur/desifued`. Private repos are fine.
2. **New → Blueprint**, pick `sushenmathur/desifued`, then choose the branch that contains `render.yaml`. That's `main` once this branch is merged, or `claude/admiring-wright-13ulxx` until then.
3. When asked for **HOST_PIN**, enter a PIN only you know (e.g. 4–6 digits). Leaving it blank means anyone with the link could control the game.
4. Click **Apply**. When the deploy turns green, your URLs are:
   - Host (your iPhone): `https://<service>.onrender.com/host`. Enter the PIN once; it's remembered on the phone.
   - Players: `https://<service>.onrender.com/`. The host screen shows this link under **Players**.
   - TV (optional): `https://<service>.onrender.com/tv` in the TV’s browser.

## Party night

- **Wake the server 2–3 minutes before guests arrive.** Free services sleep after 15 minutes idle, and the first visit takes about 30–60 s. Open `/host` early and keep it open; an open host page keeps the service awake.
- If the server restarts mid-game, nothing is lost. Your iPhone holds the game and re-sends it, and players' phones rejoin automatically with the same name and team.
- Run only **one instance** (the free plan does). The game lives in that one process's memory.

## Run locally instead (same Wi-Fi, no internet)

```bash
node server.mjs          # PORT=8080 by default; HOST_PIN=1234 node server.mjs to protect it
```

Then use `http://<laptop-ip>:8080/host` (host), `http://<laptop-ip>:8080/` (players) and `http://<laptop-ip>:8080/tv` (TV). On the laptop itself, use the IP address for the TV page too, not `localhost`, or the QR code won't work for phones.

## Offline fallback

Opening `desi-feud.html` directly (or from the claude.ai artifact) still gives the full v1 host controller with no server. There are no player phones in that mode.
