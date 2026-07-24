# Z-Discord-Bot

Discord bot built with **discord.py 2.7**, **Lavalink v4**, and **Wavelink 3.5**.

## Requirements

- Python 3.10+
- FFmpeg (for voice features)
- Lavalink server (`Lavalink.jar` in project root or elsewhere)
- Discord bot token in `.env`

## Setup

### Local testing (recommended)

Use a separate Discord **dev bot** so production on Oracle can stay online.

1. Copy the environment template:
   ```bash
   copy .env.example .env
   ```

2. Edit `.env` for local use:
   ```env
   BOT_ENV=local
   DISCORD_DEV_TOKEN=your_dev_bot_token
   DISCORD_TOKEN=your_prod_token_optional_here
   LAVALINK_HOST=127.0.0.1
   LAVALINK_PORT=433
   LAVALINK_PASSWORD=youshallnotpass
   ```

   - `BOT_ENV=local` → bot uses `DISCORD_DEV_TOKEN`
   - Docker / Oracle sets `BOT_ENV=production` → bot uses `DISCORD_TOKEN`

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Start Lavalink (restart after changing `application.yml`):
   ```bash
   java -jar Lavalink.jar
   ```
   Or with Docker: `docker compose up -d lavalink` then `python main.py`.

5. Start the bot:
   ```bash
   python main.py
   ```
   Startup logs show `Environment: local` (or `production`).

### Docker (recommended for servers)

```bash
cp .env.example .env   # edit with your token
curl -L -o Lavalink.jar https://github.com/lavalink-devs/Lavalink/releases/latest/download/Lavalink.jar
docker compose up -d --build
```

See **[DEPLOY.md](DEPLOY.md)** for Oracle Cloud ARM setup and **[DEPLOY-E2.md](DEPLOY-E2.md)** for E2 Micro (includes `deploy.sh` + MobaXterm).

Run commands from the project folder on the server (e.g. `~/Z-Discord-Bot`).

### Handy commands (Docker / server)

`docker compose restart bot` does **not** reload `.env` — it only stops and starts the same container. Environment variables are read when the container is **created**. After editing `.env` on the server, recreate the bot container:

```bash
docker compose up -d --force-recreate bot
```

| Task | Command |
|------|---------|
| Reload `.env` / token change | `docker compose up -d --force-recreate bot` |
| Full redeploy | `./deploy.sh` |
| Update code (git) | `git pull && docker compose up -d --build` |
| Status | `docker compose ps` |
| All logs (live) | `docker compose logs -f` |
| Bot logs only | `docker compose logs -f bot` |
| Lavalink logs only | `docker compose logs -f lavalink` |
| Restart bot (same env, no config change) | `docker compose restart bot` |
| Restart everything | `docker compose restart` |
| Stop | `docker compose down` |
| Start again | `docker compose up -d` |
| Rebuild bot image | `docker compose up -d --build bot` |
| Memory / CPU | `docker stats` |
| VM memory + swap | `free -h` |
| Edit env on server | `nano .env` |
| Check token is set (value hidden) | `grep '^DISCORD_TOKEN=' .env` |

**Quick rule of thumb**

| You changed… | Use |
|--------------|-----|
| `.env` only | `docker compose up -d --force-recreate bot` |
| Python code | `docker compose up -d --build bot` |
| `application.yml` / Lavalink | `docker compose up -d --force-recreate lavalink` |
| Everything / first setup | `./deploy.sh` |

## Project layout

```
config.py                 # Environment-driven settings
main.py                   # Bot entry point and service wiring
database/                 # SQLite connection + repositories
services/                 # Business logic (currency, etc.)
helpers/                  # Shared embeds, music player/views/utils
cogs/                     # Discord cog classes only
  currency.py
  fun.py
  members.py
  music.py
  pokemon.py
  simple_examples.py
  utils.py
```

## Notes

- Currency data is stored in SQLite via a lightweight repository. SQLAlchemy is intentionally not used because the schema is a single table.
- Shared embeds should use `helpers.embeds.EmbedBuilder`.
- Owner utility commands live in `cogs.utils`.

## YouTube playback troubleshooting

The error `Must find sig function` / `Must find action functions from script ... base.js` means local cipher extraction can't parse YouTube's current player scripts.

1. Use a **remote cipher** server (`plugins.youtube.remoteCipher` in `application.yml` — already pointed at the public [yt-cipher](https://github.com/kikkia/yt-cipher) instance).
2. Keep `youtube-plugin` on the latest release and recreate Lavalink after config changes.
3. On cloud VMs, enable YouTube **OAuth** with the **`TV`** client (see [DEPLOY-E2.md](DEPLOY-E2.md)).
4. Optional: run [youtube-trusted-session-generator](https://github.com/iv-org/youtube-trusted-session-generator) and set `pot.token` / `pot.visitorData` for WEB clients.
