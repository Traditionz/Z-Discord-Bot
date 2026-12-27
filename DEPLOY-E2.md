# Deploy on Oracle E2 Micro (Ubuntu) with MobaXterm + deploy.sh

E2 Micro is typically **1 OCPU / ~1 GB RAM (AMD x86_64)**. That is tight for Lavalink + a Discord bot. This guide uses Docker with low Java memory settings and a **swap file** so the VM does not crash.

### deploy.sh vs Docker — what runs what?

| | `deploy.sh` | Docker (`docker compose`) |
|---|-------------|---------------------------|
| **Where it runs** | On the Ubuntu VM (your shell over SSH) | Inside Linux containers |
| **When** | You run it manually when setting up or updating | Runs continuously after `deploy.sh` finishes |
| **Purpose** | Automates setup: install Docker, download Lavalink, create `.env`, enable YouTube OAuth flag, then **starts** Docker | Actually runs **Lavalink + bot** 24/7 with auto-restart |

```
MobaXterm SSH  →  ./deploy.sh  →  docker compose up  →  [lavalink container] [bot container]
     (you)            (host)            (Docker)              (always running)
```

## 0. Before you start (Oracle console)

1. Note your VM **Public IP**.
2. Confirm you have the SSH **private key** (`.key` / `.pem`) from instance create.
3. In **Networking → Security List / NSG** for this VCN:
   - Allow **SSH (22)** from your IP (or `0.0.0.0/0` temporarily).
   - Do **not** open Lavalink port `433` to the internet.
4. Username is usually `ubuntu` on Ubuntu images.

### Security List (UI path)

1. ☰ → **Networking** → **Virtual Cloud Networks**.
2. Open the VCN used by your VM.
3. Left menu → **Security Lists** → open the list for your subnet (often `Default Security List...`).
4. **Add Ingress Rules**:
   - Source CIDR: your public IP with `/32` (e.g. `203.0.113.25/32`)
   - Protocol: TCP
   - Destination port: `22`

## 1. Connect with MobaXterm

1. Open MobaXterm → **Session** → **SSH**.
2. Remote host: your VM public IP.
3. Username: `ubuntu`.
4. Advanced SSH settings → check **Use private key** → select your Oracle `.key` / `.pem` (or `.ppk`).
5. Click **OK** and accept the host key if prompted.

After login, the left pane shows **SFTP** for drag-and-drop uploads.

If you see `Server refused our key`: use username `ubuntu`, the private key for **this** instance, and convert `.pem` → `.ppk` with **Tools → MobaKeyGen** if needed.

## 2. First-time server prep (E2 Micro — do this once)

Swap is required on E2 micro (prevents OOM kills). `deploy.sh` installs Docker, but **not** swap.

```bash
sudo apt update
sudo apt upgrade -y
sudo apt install -y git curl ca-certificates unzip

sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

free -h   # confirm Swap ~2G
```

## 3. Put the bot code on the VM

### Option A — Git (recommended)

```bash
cd ~
git clone https://github.com/YOUR_USER/Z-Discord-Bot.git
cd Z-Discord-Bot
```

### Option B — MobaXterm SFTP upload

1. On the left SFTP pane, go to `/home/ubuntu`.
2. Drag your project folder from Windows into that pane.
3. Or zip locally, upload `Z-Discord-Bot.zip`, then:

```bash
cd ~
unzip Z-Discord-Bot.zip
cd Z-Discord-Bot
```

Make sure these files exist on the server:

- `main.py`, `Dockerfile`, `docker-compose.yml`, `application.yml`, `deploy.sh`, `requirements.txt`
- `cogs/`, `helpers/`, `database/`, `services/`, `config.py`

## 4. One-command deploy (recommended)

```bash
cd ~/Z-Discord-Bot
chmod +x deploy.sh
./deploy.sh
```

`deploy.sh` will:

1. Install Docker if missing
2. Download `Lavalink.jar` if missing
3. Create `data/` and `.env` from `.env.example` if needed
4. Append `YOUTUBE_OAUTH_ENABLED=true` for this server deployment
5. Run `docker compose up -d --build`

First build can take several minutes on E2 micro.

### If Docker says permission denied

Docker was just installed; group membership needs a new login:

1. Close the MobaXterm SSH session completely.
2. Reconnect.
3. Run again:

```bash
cd ~/Z-Discord-Bot
./deploy.sh
```

## 5. Set Discord token (and recreate bot)

```bash
nano .env
```

Set at least:

```env
DISCORD_TOKEN=your_real_token_here
```

Optional (already sensible defaults):

```env
LAVALINK_PASSWORD=youshallnotpass
# Optional. Uncomment to override the Discord application owner.
# OWNER_ID=
DEFAULT_MUSIC_VOLUME=25
MAX_MUSIC_VOLUME=75
```

- Do **not** set `LAVALINK_HOST=127.0.0.1` for Docker — compose overrides it to `lavalink`.
- Save in nano: `Ctrl+O`, Enter, then `Ctrl+X`.

```bash
chmod 700 .env
# restart does NOT reload .env — recreate the container
docker compose up -d --force-recreate bot
```

## 6. First deploy: authorize YouTube once

Cloud-provider IPs are commonly challenged by YouTube (`Sign in to confirm you're not a bot`). `deploy.sh` enables OAuth; you still authorize a burner Google account once.

**Important:** OAuth only helps when the **`TV`** client is in `application.yml` (already configured in this repo). Other clients (`WEB`, `ANDROID_*`) do **not** use the refresh token for playback.

```bash
docker compose logs -f lavalink
```

1. Open the device-login URL from the logs.
2. Sign in with a **burner** Google account (not your primary).
3. Enter the short device code (e.g. `XXX-XXX-XXXX`).
4. Copy the **long** refresh token from the logs (often starts with `1//`).
5. `Ctrl+C` to stop following logs (containers keep running).

Put the refresh token in `.env`:

```bash
nano .env
```

```env
YOUTUBE_OAUTH_ENABLED=true
YOUTUBE_OAUTH_REFRESH_TOKEN=1//your_long_refresh_token
```

Apply it:

```bash
docker compose up -d --force-recreate lavalink
```

Future deploys read the saved token automatically; you do **not** need to edit `application.yml`. Keep `.env` private and never commit the refresh token.

### Refresh / replace the YouTube OAuth token later

Use this when playback starts failing with login / “not a bot” errors, or after the refresh token stops working.

While refreshing, also update **youtube-plugin** if a newer release exists:
https://github.com/lavalink-devs/youtube-source/releases

Run these **in order** from `~/Z-Discord-Bot`:

**0. (Recommended) Update youtube-plugin version**

On your PC (or via SFTP / `git pull` on the server), edit `application.yml` and set the latest plugin version:

```yaml
lavalink:
  plugins:
    - dependency: "dev.lavalink.youtube:youtube-plugin:1.18.2"
      snapshot: false
```

Replace `1.18.2` with whatever the latest release tag is. Then make sure that file is on the server (`git pull` or SFTP upload).

**1. Clear the old token and keep OAuth enabled**

```bash
cd ~/Z-Discord-Bot
nano .env
```

Set (or update) these lines:

```env
YOUTUBE_OAUTH_ENABLED=true
YOUTUBE_OAUTH_REFRESH_TOKEN=
```

Leave `YOUTUBE_OAUTH_REFRESH_TOKEN` empty so Lavalink starts a new device-login flow. Save: `Ctrl+O`, Enter, `Ctrl+X`.

**2. Remove the cached old plugin jar, then recreate Lavalink**

Lavalink keeps downloaded plugins in a Docker volume. Clear it so the new version is downloaded:

```bash
docker compose stop lavalink
docker volume ls | grep -i plugins
```

Find the plugins volume name (often something like `z-discord-bot_lavalink-plugins`), then:

```bash
docker volume rm z-discord-bot_lavalink-plugins
```

If the name differs, use the name from `docker volume ls`. If Docker says the volume is in use:

```bash
docker compose down
docker volume rm z-discord-bot_lavalink-plugins
docker compose up -d --force-recreate
```

Otherwise:

```bash
docker compose up -d --force-recreate lavalink
```

**3. Watch for the new device code (and confirm the new plugin version)**

```bash
docker compose logs -f lavalink
```

Confirm logs mention the new plugin (e.g. `youtube-plugin-1.18.2`). Then look for a Google device-login URL and a short code like `XXX-XXX-XXXX`.

**4. Authorize in your browser**

1. Open the URL from the logs.
2. Sign in with a **burner** Google account.
3. Enter the short device code.
4. Back in the logs, copy the **long** refresh token (usually starts with `1//`).
5. Stop following logs: `Ctrl+C` (containers keep running).

**5. Save the new token in `.env`**

```bash
nano .env
```

```env
YOUTUBE_OAUTH_ENABLED=true
YOUTUBE_OAUTH_REFRESH_TOKEN=1//paste_the_long_token_here
```

Save: `Ctrl+O`, Enter, `Ctrl+X`.

**6. Recreate Lavalink again so it uses the new token**

```bash
docker compose up -d --force-recreate lavalink
docker compose logs -f lavalink
```

Confirm OAuth starts without asking for a new device code. Then test a song in Discord.

**Quick checklist (same order)**

```bash
cd ~/Z-Discord-Bot
# edit application.yml plugin version to latest, then git pull / SFTP if needed
nano .env                                          # clear YOUTUBE_OAUTH_REFRESH_TOKEN=
docker compose stop lavalink
docker volume rm z-discord-bot_lavalink-plugins    # use exact name from: docker volume ls
docker compose up -d --force-recreate lavalink
docker compose logs -f lavalink                    # confirm new plugin + authorize code
# Ctrl+C
nano .env                                          # paste YOUTUBE_OAUTH_REFRESH_TOKEN=1//...
docker compose up -d --force-recreate lavalink
docker compose logs -f lavalink                    # verify OAuth OK
```

Do **not** put the short device code (`XXX-XXX-XXXX`) in `.env` — only the long `1//...` refresh token.

### Update youtube-plugin only (keep existing refresh token)

If OAuth still works and you only need the newer plugin:

```bash
cd ~/Z-Discord-Bot
# 1) Set latest version in application.yml (git pull / SFTP)
# 2) Clear cached plugin + recreate
docker compose stop lavalink
docker volume rm z-discord-bot_lavalink-plugins    # use exact name from: docker volume ls
docker compose up -d --force-recreate lavalink
docker compose logs -f lavalink                    # confirm youtube-plugin-X.Y.Z loaded
```

Leave `YOUTUBE_OAUTH_REFRESH_TOKEN` unchanged.

## 7. Verify

```bash
docker compose ps
docker compose logs -f
```

Healthy signs:

- Lavalink: node listening / plugin loaded / OAuth ready (if configured).
- Bot: `Bot logged in as ...` and `Lavalink node connected`.

In Discord:

1. Invite the bot if needed (Connect + Speak + Send Messages).
2. Join a voice channel.
3. Run `.p never gonna give you up` (or any song).
4. Confirm audio + control panel.

## Handy commands (from `~/Z-Discord-Bot`)

`docker compose restart bot` does **not** reload `.env`. After editing `.env`, recreate:

```bash
docker compose up -d --force-recreate bot
# or for Lavalink / YouTube OAuth token:
docker compose up -d --force-recreate lavalink
```

| Task | Command |
|------|---------|
| Full redeploy / update checks | `./deploy.sh` |
| Update code (git) | `git pull && ./deploy.sh` |
| Reload `.env` (bot) | `docker compose up -d --force-recreate bot` |
| Reload `.env` (Lavalink / OAuth) | `docker compose up -d --force-recreate lavalink` |
| Status | `docker compose ps` |
| All logs | `docker compose logs -f` |
| Bot logs | `docker compose logs -f bot` |
| Lavalink logs | `docker compose logs -f lavalink` |
| Restart bot (same env) | `docker compose restart bot` |
| Stop | `docker compose down` |
| Start again | `docker compose up -d` |
| Memory / CPU | `docker stats` and `free -h` |

**Quick rule of thumb**

| You changed… | Use |
|--------------|-----|
| `.env` bot vars (e.g. `DISCORD_TOKEN`) | `docker compose up -d --force-recreate bot` |
| `.env` YouTube OAuth token | `docker compose up -d --force-recreate lavalink` |
| Python code | `git pull && ./deploy.sh` or `docker compose up -d --build bot` |
| `application.yml` | `docker compose up -d --force-recreate lavalink` |
| Everything / first setup | `./deploy.sh` |

## Updating code with MobaXterm (no git)

1. Edit files locally on Windows.
2. Drag changed files into the SFTP pane under `/home/ubuntu/Z-Discord-Bot`.
3. SSH:

```bash
cd ~/Z-Discord-Bot
./deploy.sh
```

## If it crashes / gets killed (OOM)

E2 micro is small. If logs stop or `dmesg | grep -i kill` shows OOM:

```bash
free -h
docker compose down
./deploy.sh
```

If it still dies under load:

1. Keep music sessions short / one guild at a time.
2. Move to an **Ampere A1** Always Free shape when available (much more RAM) — see [DEPLOY.md](DEPLOY.md).
3. Run Lavalink on a second free host (advanced).

## Security checklist

- Never commit `.env` or paste Discord / YouTube tokens in Discord/chat.
- Keep SSH key private.
- Prefer SSH from your IP only.
- Do not open port `433` publicly.
- Regenerate Discord token (and re-do YouTube OAuth) if either was ever exposed.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Permission denied on Docker | Log out/in after `usermod -aG docker`, then `./deploy.sh` |
| Bot can't reach Lavalink | `.env` must not force `LAVALINK_HOST=127.0.0.1` under Docker |
| YouTube “requires login” / “not a bot” | Confirm `TV` is in clients list; complete OAuth; set `YOUTUBE_OAUTH_REFRESH_TOKEN`; recreate Lavalink |
| OAuth set but still fails | OAuth only applies via `TV` client — older configs without `TV` ignore the refresh token |
| YouTube “Must find sig function” / AAC decode errors | Update `youtube-plugin` version in `application.yml`, delete plugins volume, recreate Lavalink; keep `remoteCipher` |
| Bot can't connect to Lavalink on startup | Normal race on E2 — Lavalink boots slowly; bot retries automatically |
| Device code vs refresh token | Short `XXX-XXX-XXXX` = device code; long `1//...` = refresh token for `.env` |
| `.env` change ignored | Use `--force-recreate`, not `restart` |
| `DISCORD_TOKEN` missing | Edit `.env`, then `docker compose up -d --force-recreate bot` |
| Build stuck | Wait; E2 is slow. Check `docker compose logs -f` |
