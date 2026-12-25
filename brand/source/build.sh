#!/usr/bin/env bash
# Rebuilds brand/banner.png and brand/banner.gif from a fresh run of the scraper.
# Needs what README.md beside this file lists.
set -euo pipefail

src="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$src/../.." && pwd)"
work="$(mktemp -d)"
cleanup() {
  pg_ctl -D "$work/data" -m immediate -w stop >/dev/null 2>&1 || true
  rm -rf "$work"
}
trap cleanup EXIT

# The tables live in the database repository; this is the commit the banner was drawn with.
schema=https://raw.githubusercontent.com/daily-coding-problem/database/5abead9ea6ace04fef1cd8d12b28072dfad57a03/init.sql
curl -sSf "$schema" -o "$work/init.sql"

git -C "$root" submodule update --init
(cd "$root" && flox activate -- env POETRY_VIRTUALENVS_CREATE=true POETRY_VIRTUALENVS_IN_PROJECT=true \
  UV_PYTHON_INSTALL_DIR=.uv-python uvx --managed-python --python 3.9 poetry@1.8.5 install --no-root)

# A throwaway server that listens on 127.0.0.1 only and has no Unix socket.
# Homebrew's PostgreSQL refuses to start on macOS without a valid LC_ALL.
# PGSERVICE and PGHOSTADDR would override PGHOST and send init.sql, which drops
# tables, to the caller's own server.
unset PGSERVICE
export LC_ALL=C PGHOST=127.0.0.1 PGHOSTADDR=127.0.0.1 PGPORT=$((20000 + RANDOM % 20000)) PGUSER=banner PGDATABASE=banner
initdb -D "$work/data" -U "$PGUSER" --auth=trust --locale=C -E UTF8 >/dev/null
if ! pg_ctl -D "$work/data" -w -l "$work/postgres.log" \
  -o "-p $PGPORT -c listen_addresses=127.0.0.1 -c unix_socket_directories=''" start >/dev/null; then
  cat "$work/postgres.log" >&2
  exit 1
fi
createdb "$PGDATABASE"
PGOPTIONS='-c client_min_messages=warning' psql --no-psqlrc --set ON_ERROR_STOP=1 --quiet --file "$work/init.sql"

bash "$src/capture.sh" "$work"

cp "$src/package.json" "$src/package-lock.json" "$work/"
(cd "$work" && npm ci --loglevel=error --no-fund --no-audit)
NODE_PATH="$work/node_modules" node "$src/draw.js" "$work"
ffmpeg -v error -y -f concat -safe 0 -i "$work/frames.txt" \
  -vf "fps=10,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" \
  -t "$(cat "$work/seconds.txt")" -loop 0 "$root/brand/banner.gif"
cp "$work/banner.png" "$root/brand/banner.png"
echo "wrote brand/banner.png and brand/banner.gif"
