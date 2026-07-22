# Z-Discord-Bot

Discord bot built with **discord.py 2.7**, **Lavalink v4**, and **Wavelink 3.5**.

## Requirements

- Python 3.10+
- FFmpeg (for voice features)
- Lavalink server (`Lavalink.jar` in project root or elsewhere)
- Discord bot token in `.env`

## Setup

1. Copy the environment template:
   ```bash
   copy .env.example .env
   ```

2. Edit `.env`:
   ```env
   DISCORD_TOKEN=your_token_here
   DATABASE_PATH=data/zibot.db
   PROFILES_PATH=profiles.json
   LAVALINK_HOST=127.0.0.1
   LAVALINK_PORT=433
   LAVALINK_PASSWORD=youshallnotpass
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Start Lavalink:
   ```bash
   java -jar Lavalink.jar
   ```

5. Start the bot:
   ```bash
   python main.py
   ```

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
