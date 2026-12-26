# DESI FEUD

Host-controlled, Family Feud–style Indian party game for phones.

- `desi-feud.html`: host controller (works offline on its own)
- `player.html`: player phones (join, buzzer, live board)
- `tv.html`: TV view for the shared screen (`/tv`): join QR code, live board, scores and sounds
- `server.mjs`: zero-dependency relay that serves them all and keeps them in sync

Deploy: the live server is Render at https://desi-feud.onrender.com ([DEPLOY.md](DEPLOY.md)). A move to a Raspberry Pi is planned but not set up yet ([DEPLOY-PI.md](DEPLOY-PI.md)). Project rules: [CLAUDE.md](CLAUDE.md).
