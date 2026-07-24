# Deploy on Oracle Cloud ARM (Ubuntu)

This guide assumes an **Ampere A1** VM running **Ubuntu 22.04/24.04 ARM64**.

## Should you use Docker?

**Yes — recommended.** One command starts Lavalink and the bot together, with auto-restart on crash or reboot.

Without Docker you must run two terminals (or two systemd units) and manage Java + Python separately.

### deploy.sh vs Docker — what runs what?

| | `deploy.sh` | Docker (`docker compose`) |
|---|-------------|---------------------------|
| **Where it runs** | On the Ubuntu VM (your shell over SSH) | Inside Linux containers |
| **When** | You run it manually when setting up or updating | Runs continuously after `deploy.sh` (or `docker compose up`) finishes |
| **Purpose** | Automates setup: install Docker, download Lavalink, create `.env`, then **starts** Docker | Actually runs **Lavalink + bot** 24/7 with auto-restart |

**Order:** `deploy.sh` runs **first on the host**, then it calls `docker compose up -d --build`. Docker does not run `deploy.sh` — it's the other way around.

```
MobaXterm SSH  →  ./deploy.sh  →  docker compose up  →  [lavalink container] [bot container]
     (you)            (host)            (Docker)              (always running)
```

After the first deploy, you usually only need:

```bash
git pull && docker compose up -d --build   # update
docker compose logs -f                       # debug
```

You do **not** need to run `deploy.sh` every day unless you want the full setup checks again.

## 1. Create the Oracle VM

1. Oracle Cloud → Create VM → **Arm (Ampere)** shape.
2. Image: **Ubuntu 22.04** (aarch64).
3. Shape: e.g. **2 OCPU / 12 GB RAM** (well within Always Free limits).
4. Download your **SSH private key** (`.key` file) when prompted.
5. Assign a **public IP** to the instance.

**Do not pick AMD Micro or APEX** — use Arm Compute.

## 2. Connect with MobaXterm (Windows)

Yes, **MobaXterm works well** for this.

1. **Session → SSH**
2. Remote host: your VM **public IP**
3. Username: `ubuntu`
4. Advanced → **Use private key** → select your Oracle `.key` file
5. Connect

After login:

- Left sidebar **SFTP** appears automatically — drag/drop files to upload.
- Or use the terminal for `git clone`.

## 3. Upload the code

**Option A — Git (best for updates):**

```bash
sudo apt update
sudo apt install -y git
git clone https://github.com/YOUR_USER/Z-Discord-Bot.git
cd Z-Discord-Bot
```

**Option B — MobaXterm SFTP:**

Upload the project folder to `/home/ubuntu/Z-Discord-Bot`.

## 4. One-command deploy (recommended)

From the project folder on the VM:

```bash
cd ~/Z-Discord-Bot
chmod +x deploy.sh
./deploy.sh
```

`deploy.sh` installs Docker (if needed), downloads `Lavalink.jar`, creates `.env` from the example, then runs `docker compose up -d --build`.

Edit your token before expecting the bot to come online:

```bash
nano .env   # set DISCORD_TOKEN=...
docker compose restart bot
```

### Manual setup (same result, more steps)

<details>
<summary>Click if you prefer not to use deploy.sh</summary>

## 4a. Install Docker on the VM

```bash
sudo apt update
sudo apt install -y ca-certificates curl
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu
```

Log out and back in (or reconnect SSH) so the `docker` group applies.

## 5. Download Lavalink

```bash
cd ~/Z-Discord-Bot
curl -L -o Lavalink.jar \
  https://github.com/lavalink-devs/Lavalink/releases/latest/download/Lavalink.jar
```

## 6. Configure environment

```bash
cp .env.example .env
nano .env
```

Set at minimum:

```env
DISCORD_TOKEN=your_token
LAVALINK_PASSWORD=youshallnotpass
```

`docker-compose.yml` already sets `LAVALINK_HOST=lavalink` for the bot container.

## 7. Start everything

```bash
cd ~/Z-Discord-Bot
docker compose up -d --build
```

Check logs:

```bash
docker compose logs -f
docker compose logs -f bot
docker compose logs -f lavalink
```

</details>

## Daily commands

| Task | Command |
|------|---------|
| Start | `docker compose up -d` |
| Stop | `docker compose down` |
| Restart bot only | `docker compose restart bot` |
| Update code | `git pull && docker compose up -d --build` |
| View logs | `docker compose logs -f` |

## Firewall notes

- The bot only needs **outbound** internet (Discord, YouTube, PokeAPI).
- You do **not** need to open Lavalink port `433` to the public internet when bot and Lavalink run in the same Docker network.
- Oracle **Security List / Ingress**: default SSH (22) from your IP is enough.

## Auto-start on reboot

Docker Compose with `restart: unless-stopped` (already in `docker-compose.yml`) brings services back after a VM reboot once Docker is running.

Optional: enable Docker at boot:

```bash
sudo systemctl enable docker
```

## Troubleshooting

- **YouTube errors:** see README → YouTube playback troubleshooting.
- **Bot can't reach Lavalink:** ensure `.env` does not override `LAVALINK_HOST` back to `127.0.0.1` when using Docker (use `lavalink` or remove `LAVALINK_HOST` from `.env`).
- **Permission denied on data/:** `mkdir -p data && chmod 755 data`
