#!/usr/bin/env bash
# Install the DESI FEUD game server on a Raspberry Pi as a systemd service.
# Run from the repo cloned at /opt/desi-feud:   sudo ./deploy/pi/install.sh
# Optional: choose the host PIN yourself:       sudo HOST_PIN=123456 ./deploy/pi/install.sh
# Safe to re-run (e.g. after an update): it keeps your existing PIN unless you pass a new one.
set -euo pipefail

APP_DIR=/opt/desi-feud
ENV_FILE=/etc/desi-feud.env
UNIT=/etc/systemd/system/desi-feud.service
SVC_USER=desifeud
NODE_MAJOR_WANTED=22

say()  { printf '\n\033[1;33m==> %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31mError: %s\033[0m\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || fail "run with sudo:  sudo ./deploy/pi/install.sh"

REPO_DIR=$(cd "$(dirname "$0")/../.." && pwd)
[ "$REPO_DIR" = "$APP_DIR" ] || fail "the repo must be cloned at $APP_DIR (found $REPO_DIR). See DEPLOY-PI.md, step 2."
[ -f "$APP_DIR/server.mjs" ] || fail "$APP_DIR/server.mjs not found — is this the desifued repo?"

# ---------- platform ----------
case "$(uname -m)" in
  aarch64|arm64|armv7l|x86_64) ;;
  *) fail "unsupported CPU '$(uname -m)'. Current Node.js needs a 64-bit or ARMv7 board (Pi 2/3/4/5, Zero 2 W)." ;;
esac
. /etc/os-release
case " ${ID:-} ${ID_LIKE:-} " in
  *" debian "*|*" raspbian "*) ;;
  *) fail "this installer expects Raspberry Pi OS / Debian (found '${PRETTY_NAME:-unknown}')." ;;
esac

# ---------- Node.js (>= 18; installs 22 LTS from NodeSource if needed) ----------
node_major() { command -v node >/dev/null 2>&1 && node -p 'process.versions.node.split(".")[0]' || echo 0; }
if [ "$(node_major)" -lt 18 ]; then
  say "Installing Node.js $NODE_MAJOR_WANTED LTS (NodeSource)"
  apt-get update -y
  apt-get install -y ca-certificates curl gnupg
  curl -fsSL "https://deb.nodesource.com/setup_${NODE_MAJOR_WANTED}.x" | bash -
  apt-get install -y nodejs
fi
NODE_BIN=$(command -v node)
say "Using Node.js $(node --version) at $NODE_BIN"

# ---------- service user ----------
if ! id -u "$SVC_USER" >/dev/null 2>&1; then
  say "Creating system user '$SVC_USER'"
  useradd --system --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin "$SVC_USER"
fi
# The service only needs to read the app files.
chmod -R o+rX "$APP_DIR"

# ---------- settings ----------
random_pin() { printf '%06d' $(( $(od -An -N4 -tu4 /dev/urandom | tr -d ' ') % 1000000 )); }
if [ -n "${HOST_PIN:-}" ]; then
  PIN="$HOST_PIN"
elif [ -f "$ENV_FILE" ] && grep -q '^HOST_PIN=.' "$ENV_FILE"; then
  PIN=$(sed -n 's/^HOST_PIN=//p' "$ENV_FILE")
else
  PIN=$(random_pin)
fi
PORT=$( { [ -f "$ENV_FILE" ] && sed -n 's/^PORT=//p' "$ENV_FILE"; } || true); PORT=${PORT:-8080}
say "Writing $ENV_FILE"
umask 027
cat > "$ENV_FILE" <<EOF
# DESI FEUD server settings (read by desi-feud.service). Re-run install.sh after editing.
# HOST=127.0.0.1: only this Pi (and the Cloudflare Tunnel on it) can reach the server, not the rest of the LAN.
HOST=127.0.0.1
PORT=$PORT
# Required on a public URL: the host enters it once on /host.
HOST_PIN=$PIN
EOF
chown root:"$SVC_USER" "$ENV_FILE"; chmod 640 "$ENV_FILE"
umask 022

# ---------- systemd service ----------
say "Installing and starting desi-feud.service"
sed "s#^ExecStart=/usr/bin/node #ExecStart=$NODE_BIN #" "$APP_DIR/deploy/pi/desi-feud.service" > "$UNIT"
chmod 644 "$UNIT"
systemctl daemon-reload
systemctl enable desi-feud.service >/dev/null
systemctl restart desi-feud.service

# ---------- health check ----------
for _ in $(seq 1 20); do
  if curl -fsS "http://127.0.0.1:$PORT/healthz" >/dev/null 2>&1; then
    say "DESI FEUD is running on http://127.0.0.1:$PORT"
    printf '   Host PIN: \033[1m%s\033[0m   (also in %s)\n' "$PIN" "$ENV_FILE"
    printf '   Next: set up the Cloudflare Tunnel (DEPLOY-PI.md, step 4).\n\n'
    exit 0
  fi
  sleep 0.5
done
systemctl --no-pager status desi-feud.service || true
fail "the server didn't answer on port $PORT. Check: journalctl -u desi-feud -n 50"
