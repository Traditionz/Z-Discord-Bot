# Deploy on Oracle E2 Micro (Ubuntu) with MobaXterm

E2 Micro is typically **1 OCPU / ~1 GB RAM (AMD x86_64)**. That is tight for Lavalink + a Discord bot. This guide uses Docker with low Java memory settings and a **swap file** so the VM does not crash.

## 0. Before you start (Oracle console)

1. Note your VM **Public IP**.
2. Confirm you have the SSH **private key** (`.key` / `.pem`) from instance create.
3. In **Networking → Security List / NSG** for this VCN:
   - Allow **SSH (22)** from your IP (or `0.0.0.0/0` temporarily).
   - Do **not** open Lavalink port `433` to the internet.
4. Username is usually `ubuntu` on Ubuntu images.

## 1. Connect with MobaXterm

1. Open MobaXterm → **Session** → **SSH**.
2. Remote host: your VM public IP.
3. Username: `ubuntu`.
4. Advanced SSH settings → check **Use private key** → select your Oracle `.key` / `.pem`.
5. Click **OK** and accept the host key if prompted.

After login, the left pane shows **SFTP** for drag-and-drop uploads.

## 2. First-time server prep (run in SSH)

```bash
sudo apt update
sudo apt upgrade -y
sudo apt install -y git curl ca-certificates

# Swap is required on E2 micro (prevents OOM kills).
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

free -h   # confirm Swap ~2G
```

## 3. Install Docker

```bash
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu
```

**Disconnect SSH and reconnect** (MobaXterm: close session, open again) so Docker group applies.

```bash
docker --version
docker compose version
```

## 4. Put the bot code on the VM

### Option A — Git (recommended)

On your PC: push this repo to GitHub (private is fine).

On the VM:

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
sudo apt install -y unzip
unzip Z-Discord-Bot.zip
cd Z-Discord-Bot
```

Make sure these files exist on the server:

- `main.py`, `Dockerfile`, `docker-compose.yml`, `application.yml`, `requirements.txt`
- `cogs/`, `helpers/`, `database/`, `services/`, `config.py`

## 5. Download Lavalink

```bash
cd ~/Z-Discord-Bot
curl -fsSL -o Lavalink.jar \
  https://github.com/lavalink-devs/Lavalink/releases/latest/download/Lavalink.jar
ls -lh Lavalink.jar
```

## 6. Create `.env` (token stays on the server)

```bash
cp .env.example .env
nano .env
```

Set at least:

```env
DISCORD_TOKEN=your_real_token_here
LAVALINK_PASSWORD=youshallnotpass
OWNER_ID=118882030116274176
DEFAULT_MUSIC_VOLUME=50
MAX_MUSIC_VOLUME=50
```

- Do **not** set `LAVALINK_HOST=127.0.0.1` for Docker — compose overrides it to `lavalink`.
- Save in nano: `Ctrl+O`, Enter, then `Ctrl+X`.

```bash
mkdir -p data
chmod 700 .env
```

## 7. Start the bot

```bash
cd ~/Z-Discord-Bot
docker compose up -d --build
```

First build can take several minutes on E2 micro.

Check status:

```bash
docker compose ps
docker compose logs -f
```

Healthy signs:

- Lavalink log shows node listening / plugin loaded.
- Bot log shows: `Bot logged in as ...` and `Lavalink node connected`.

Detach from logs: `Ctrl+C` (containers keep running).

### First deploy: authorize YouTube once

Docker enables YouTube OAuth automatically because cloud-provider IP addresses
are commonly challenged. Follow the device-login URL and code shown by:

```bash
docker compose logs -f lavalink
```

Use a burner Google account, not your primary account. After authorization,
copy the refresh token printed by Lavalink into the server's `.env`:

```env
YOUTUBE_OAUTH_REFRESH_TOKEN=the_printed_refresh_token
```

Recreate Lavalink so Docker loads the new environment variable:

```bash
docker compose up -d --force-recreate lavalink
```

Future deploys read the saved token automatically; you do not need to edit
`application.yml`. Keep `.env` private and never commit the refresh token.

## 8. Verify in Discord

1. Invite the bot if needed (Connect + Speak + Send Messages).
2. Join a voice channel.
3. Run `.p never gonna give you up` (or any song).
4. Confirm audio + control panel.

## Daily commands (from `~/Z-Discord-Bot`)

| Task | Command |
|------|---------|
| Logs | `docker compose logs -f` |
| Restart bot | `docker compose restart bot` |
| Restart all | `docker compose restart` |
| Stop | `docker compose down` |
| Update from git | `git pull && docker compose up -d --build` |
| Memory check | `free -h` and `docker stats` |

## If it crashes / gets killed (OOM)

E2 micro is small. If `docker compose logs` stops or `dmesg | grep -i kill` shows OOM:

```bash
# Confirm swap is on
free -h

# Restart with low memory settings (already in docker-compose.yml)
docker compose down
docker compose up -d --build
```

If it still dies under load, options are:

1. Keep music sessions short / one guild at a time.
2. Move to an **Ampere A1** Always Free shape when available (much more RAM).
3. Run Lavalink on a second free host and point `LAVALINK_HOST` at it (advanced).

## Updating code with MobaXterm (no git)

1. Edit files locally on Windows.
2. Drag changed files into the SFTP pane under `/home/ubuntu/Z-Discord-Bot`.
3. SSH:

```bash
cd ~/Z-Discord-Bot
docker compose up -d --build
```

## Security checklist

- Never commit `.env` or paste your token in Discord/chat.
- Keep SSH key private.
- Prefer SSH from your IP only.
- Do not open port `433` publicly.
- Regenerate Discord token if it was ever exposed.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Permission denied on Docker | Log out/in after `usermod -aG docker` |
| Bot can't reach Lavalink | `.env` must not force `LAVALINK_HOST=127.0.0.1` under Docker |
| YouTube cipher errors | Update youtube-plugin in `application.yml`, delete old jars in the plugins volume, restart |
| `DISCORD_TOKEN` missing | Edit `.env`, then `docker compose restart bot` |
| Build stuck | Wait; E2 is slow. Check `docker compose logs -f` |
