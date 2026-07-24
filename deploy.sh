#!/usr/bin/env bash
# One-time / repeat deploy helper for Ubuntu ARM (Oracle Cloud, etc.)
#
# What this script does:
#   1. Runs on the VM itself (via SSH / MobaXterm) — NOT inside a container.
#   2. Prepares the host (Docker, Lavalink.jar, .env, data/).
#   3. Calls `docker compose` so Docker starts the bot + Lavalink containers.
#
# deploy.sh is the installer/convenience wrapper.
# Docker is what actually runs your bot 24/7.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

info() { echo "==> $*"; }
warn() { echo "WARNING: $*" >&2; }

# --- Docker on the host (install if missing) ---------------------------------

if ! command -v docker >/dev/null 2>&1; then
  info "Installing Docker..."
  sudo apt-get update
  sudo apt-get install -y ca-certificates curl
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER" || true
  warn "Docker was just installed. If 'docker compose' fails with permission denied,"
  warn "log out of SSH and reconnect, then run: ./deploy.sh"
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "ERROR: 'docker compose' is not available." >&2
  exit 1
fi

# --- App files ---------------------------------------------------------------

if [[ ! -f Lavalink.jar ]]; then
  info "Downloading Lavalink.jar..."
  curl -fsSL -o Lavalink.jar \
    https://github.com/lavalink-devs/Lavalink/releases/latest/download/Lavalink.jar
fi

mkdir -p data

if [[ ! -f .env ]]; then
  info "Creating .env from .env.example — edit DISCORD_TOKEN before relying on production!"
  cp .env.example .env
  warn ".env was created. Run: nano .env  and set DISCORD_TOKEN=..."
fi

if ! grep -q '^DISCORD_TOKEN=.\+' .env 2>/dev/null; then
  warn "DISCORD_TOKEN is empty in .env. The bot will not connect until you set it."
fi

# Oracle/cloud deployments commonly need OAuth because YouTube challenges
# datacenter IP addresses. Keep local Docker OAuth off unless explicitly enabled.
if ! grep -q '^YOUTUBE_OAUTH_ENABLED=' .env 2>/dev/null; then
  info "Enabling YouTube OAuth for this server deployment..."
  printf '\nYOUTUBE_OAUTH_ENABLED=true\n' >> .env
fi

# --- Start containers (Docker runs the bot + Lavalink) -----------------------

info "Building and starting containers..."
docker compose up -d --build

info "Done. Useful commands:"
echo "  docker compose logs -f          # all logs"
echo "  docker compose logs -f bot      # bot only"
echo "  docker compose logs -f lavalink # lavalink only"
echo "  docker compose restart bot      # restart bot after .env change"
echo "  docker compose down             # stop everything"

if ! grep -q '^YOUTUBE_OAUTH_REFRESH_TOKEN=.\+' .env 2>/dev/null; then
  warn "YouTube OAuth needs one-time authorization on a new server."
  warn "Run: docker compose logs -f lavalink"
  warn "Follow the device-login prompt, then save the printed refresh token in .env."
fi
