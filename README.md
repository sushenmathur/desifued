# DESI FEUD

Host-controlled, Family Feud–style Indian party game for phones.

- `desi-feud.html`: host controller (works offline on its own)
- `player.html`: player phones (join, buzzer, live board)
- `tv.html`: TV view for the shared screen (`/tv`): join QR code, live board, scores and sounds
- `server.mjs`: zero-dependency relay that serves them all and keeps them in sync

Deploy: the main server is a Raspberry Pi at https://desifeud.sushenmathur.com ([DEPLOY-PI.md](DEPLOY-PI.md)), with Render as the backup ([DEPLOY.md](DEPLOY.md)). Project rules: [CLAUDE.md](CLAUDE.md).
