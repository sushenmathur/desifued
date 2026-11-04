#!/usr/bin/env bash
# Update the Pi to the latest DESI FEUD on main and restart the server.
# Run as your normal user (NOT with sudo), from anywhere:   /opt/desi-feud/deploy/pi/update.sh
# It asks for your password once, to restart the service.
set -euo pipefail
APP_DIR=/opt/desi-feud

[ "$(id -u)" -ne 0 ] || { echo "Run without sudo, so git uses your own GitHub access." >&2; exit 1; }
cd "$APP_DIR"

before=$(git rev-parse --short HEAD)
git pull --ff-only origin main
after=$(git rev-parse --short HEAD)
chmod -R o+rX "$APP_DIR"

sudo systemctl restart desi-feud.service
PORT=$(sudo sed -n 's/^PORT=//p' /etc/desi-feud.env); PORT=${PORT:-8080}
for _ in $(seq 1 20); do
  if curl -fsS "http://127.0.0.1:$PORT/healthz" >/dev/null 2>&1; then
    if [ "$before" = "$after" ]; then echo "Already up to date ($after); server restarted and healthy."
    else echo "Updated $before -> $after; server restarted and healthy."; fi
    exit 0
  fi
  sleep 0.5
done
echo "The server didn't come back. Check: journalctl -u desi-feud -n 50" >&2
exit 1
