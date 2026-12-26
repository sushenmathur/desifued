# Hosting DESI FEUD on a Raspberry Pi — https://desifeud.sushenmathur.com

> **Not set up yet.** The game currently runs on Render at https://desi-feud.onrender.com; see [DEPLOY.md](DEPLOY.md). The addresses below work only once you've finished this guide.

Your Raspberry Pi (4 or 5) runs the game server, and a **Cloudflare Tunnel** publishes it at
**https://desifeud.sushenmathur.com**. You don't need any router port-forwarding, your home IP stays
hidden, and HTTPS is free. Render (https://desi-feud.onrender.com) stays deployed as a **backup**.

- Host (your iPhone): `https://desifeud.sushenmathur.com/host`. Enter the host PIN once.
- TV (optional): open `https://desifeud.sushenmathur.com/tv` in the TV's browser, or on a laptop plugged into the TV. No PIN needed.
- Players: `https://desifeud.sushenmathur.com/`.

Setup takes about 30 minutes, once. After that the Pi starts everything by itself whenever it powers on.

---

## What you need

- **A Raspberry Pi 4 or 5** with a microSD card (16 GB or more) and its power supply. Ethernet is the most reliable connection, but Wi-Fi is fine.
- **A free Cloudflare account** with `sushenmathur.com` added.
  - If the domain's DNS isn't on Cloudflare yet: in Cloudflare, choose **Add a site**, enter `sushenmathur.com` and pick the Free plan.
  - Cloudflare gives you two nameservers. Change the nameservers to those two at the place you bought the domain.
  - Wait until Cloudflare shows the site as **Active**. This usually takes minutes, but can take a few hours.
  - Existing records (email, website) are copied across, but check them before switching the nameservers.
- **Access to the `sushenmathur/desifued` GitHub repo.** It's private, so the Pi needs read access (step 2).

---

## 1. Prepare the Pi

1. Use **Raspberry Pi Imager** on your computer:
   - **OS:** *Raspberry Pi OS Lite (64-bit)*.
   - **Settings (⚙️):**
     - hostname `desi-feud`
     - your username and password
     - your Wi-Fi (if not using Ethernet)
     - **Enable SSH**
2. Boot the Pi, then from your computer run:

```bash
ssh <your-username>@desi-feud.local
```

3. Update it:

```bash
sudo apt update && sudo apt full-upgrade -y && sudo apt install -y git curl
```

## 2. Get the game onto the Pi

The repo is private, so the Pi needs read access. The simplest way is a **read-only deploy key**:

1. On the Pi:

```bash
ssh-keygen -t ed25519 -N "" -f ~/.ssh/desifued_deploy -C "desi-feud pi"
```

```bash
cat ~/.ssh/desifued_deploy.pub
```

2. On GitHub, open **sushenmathur/desifued → Settings → Deploy keys → Add deploy key**. Paste the key, leave **Allow write access unticked**, and save.
3. Back on the Pi, tell git to use that key for GitHub:

```bash
printf 'Host github.com\n  IdentityFile ~/.ssh/desifued_deploy\n  IdentitiesOnly yes\n' >> ~/.ssh/config
```

4. Clone it to `/opt/desi-feud`, which is where the installer expects it:

```bash
sudo mkdir -p /opt/desi-feud && sudo chown "$USER" /opt/desi-feud
```

```bash
git clone git@github.com:sushenmathur/desifued.git /opt/desi-feud
```

*(Alternative: install the GitHub CLI and use `gh auth login`, then `gh repo clone sushenmathur/desifued /opt/desi-feud`.)*

## 3. Install the game server

```bash
cd /opt/desi-feud && sudo ./deploy/pi/install.sh
```

The installer:
- installs Node.js 22 if needed
- creates a locked-down `desifeud` service user
- writes the settings to `/etc/desi-feud.env`
- starts the **desi-feud** service, so it runs at every boot and restarts if it ever stops

**It ends by printing your host PIN. Write it down.** Your iPhone asks for it once, on `/host`, so nobody else who finds the link can run the game.

- To choose your own PIN instead: `sudo HOST_PIN=123456 ./deploy/pi/install.sh`
- It's safe to run again: it keeps your PIN unless you pass a new one.

The server only answers **on the Pi itself** (`127.0.0.1:8080`), not to the rest of your network. The tunnel in the next step is the only way in. To check it locally:

```bash
curl http://127.0.0.1:8080/healthz
```

You should see `{"ok":true}`.

## 4. Create the Cloudflare Tunnel

1. Install `cloudflared` on the Pi, from Cloudflare's own package repo:

```bash
sudo mkdir -p --mode=0755 /usr/share/keyrings
```

```bash
curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg | sudo tee /usr/share/keyrings/cloudflare-main.gpg >/dev/null
```

```bash
echo 'deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main' | sudo tee /etc/apt/sources.list.d/cloudflared.list
```

```bash
sudo apt update && sudo apt install -y cloudflared
```

2. In the Cloudflare dashboard, open **Zero Trust**, then **Networks → Tunnels**. Cloudflare renames menus now and then; look for "Tunnels".
   1. Choose **Create a tunnel**, then **Cloudflared**, and name it `desi-feud`.
   2. Choose **Debian** and **arm64**. Cloudflare shows a command like `sudo cloudflared service install eyJ…`. **Run that one command on the Pi.** It installs the tunnel as a service that starts at boot. The long token in it is a secret; don't share it or commit it.
   3. The dashboard should show the connector as **Healthy**. Choose **Next**.
3. **Public hostname:**

   | Field | Value |
   |---|---|
   | Subdomain | `desifeud` |
   | Domain | `sushenmathur.com` |
   | Service type | `HTTP` |
   | URL | `127.0.0.1:8080` |

   Save. Cloudflare creates the `desifeud.sushenmathur.com` DNS record for you.

4. **Two Cloudflare settings to check** for `sushenmathur.com`:
   - **Rocket Loader: off** (Speed → Optimisation → Content Optimisation). It rewrites in-page scripts, and DESI FEUD's pages are single files with in-page scripts.
   - **Under Attack Mode / Bot Fight Mode: off.** They can show players a challenge page instead of the game.

   Caching isn't a concern: the server marks every page and live update "no-store".

## 5. Test it

1. On your iPhone, open **https://desifeud.sushenmathur.com/host** and enter the PIN. The Players panel should show **● LIVE**.
2. On another phone, **on mobile data** to prove it works from outside your home, open **https://desifeud.sushenmathur.com/** and join.
3. Start a game, pick the face-off pair, tap ⚡ BUZZER ON, and reveal an answer. The panel should flip with the ding on the player's phone.
4. Reboot the Pi (`sudo reboot`). After about a minute, both links should work again without you doing anything.

---

## Updating the Pi to the latest version

Render updates itself from GitHub; the Pi updates when you tell it to:

```bash
/opt/desi-feud/deploy/pi/update.sh
```

Run it as your normal user, without `sudo`. It pulls the latest `main`, restarts the server, and checks it's healthy. Don't update in the middle of a game. Restarting is safe, though: the host phone holds the game and re-sends it, and players rejoin automatically.

## Party night checklist

- [ ] Pi powered on and connected; ideally plugged into the router by Ethernet.
- [ ] Run `update.sh` the day before, if there were changes.
- [ ] https://desifeud.sushenmathur.com/host opens on your iPhone and shows **● LIVE**.
- [ ] If you're using a TV: `/tv` is open, shows **● LIVE**, and you've pressed OK (or clicked) once to turn on sound.
- [ ] A player phone can join.
- [ ] **Backup plan:** if your home internet or the Pi fails, everyone switches to **https://desi-feud.onrender.com** (host: `/host`). Open it 2–3 minutes early, as Render's free plan takes 30–60 s to wake.

## Troubleshooting

| Problem | Check |
|---|---|
| Site shows a Cloudflare error (502 / 1033) | Is the server running? `systemctl status desi-feud`. Is the tunnel Healthy in Zero Trust → Tunnels? `systemctl status cloudflared` on the Pi. |
| Server not running | `journalctl -u desi-feud -n 50` shows why. Fix, then `sudo systemctl restart desi-feud`. |
| Host page asks for the PIN again | It's in `/etc/desi-feud.env`: `sudo grep HOST_PIN /etc/desi-feud.env` |
| Players don't update live | Live updates use one long-lived connection. The server pings every 20 s, well inside Cloudflare's 100 s idle limit. Check Rocket Loader is off, then reload the page. |
| `install.sh` says the repo must be at /opt/desi-feud | Clone it there (step 2), then run the installer from that folder. |
| Want to change the port | Edit `PORT=` in `/etc/desi-feud.env`, re-run `install.sh`, and update the tunnel's URL to match. |

## Files

- `deploy/pi/install.sh`: one-time installer, safe to re-run.
- `deploy/pi/desi-feud.service`: the systemd service (runs `node server.mjs` as the `desifeud` user, with hardening).
- `deploy/pi/update.sh`: pull the latest `main` and restart.
- `/etc/desi-feud.env` (on the Pi, not in git): `HOST=127.0.0.1`, `PORT=8080`, `HOST_PIN`.
