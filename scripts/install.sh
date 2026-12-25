#!/usr/bin/env bash
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP="$DEST/backups/claude-home-$STAMP"
CHECK=0
[ "${1:-}" = "--check" ] && CHECK=1
drift=0

link() {
  local src="$REPO/$1" dst="${3:-$DEST}/$2"
  if [ -L "$dst" ] && [ "$(readlink "$dst")" = "$src" ]; then
    return 0
  fi
  if [ "$CHECK" = 1 ]; then
    echo "not linked: $dst"
    drift=1
    return 0
  fi
  mkdir -p "$(dirname "$dst")"
  if [ -L "$dst" ]; then
    ln -sfn "$src" "$dst"
  elif [ -d "$dst" ]; then
    mkdir -p "$BACKUP/$(dirname "$2")"
    mv "$dst" "$BACKUP/$2"
    ln -s "$src" "$dst"
  elif [ -e "$dst" ]; then
    mkdir -p "$BACKUP/$(dirname "$2")"
    cp -p "$dst" "$BACKUP/$2"
    ln -s "$src" "$dst.tmp-$STAMP"
    mv -f "$dst.tmp-$STAMP" "$dst"
  else
    ln -s "$src" "$dst"
  fi
  echo "linked: $dst"
}

link CLAUDE.md CLAUDE.md
link reference reference
link hooks/personal-config hooks/personal-config
for f in "$REPO"/hooks/*.sh; do
  link "hooks/$(basename "$f")" "hooks/$(basename "$f")"
done
for f in "$REPO"/agents/*.md; do
  link "agents/$(basename "$f")" "agents/$(basename "$f")"
done
for d in "$REPO"/skills/*/; do
  name="$(basename "$d")"
  link "skills/$name" "skills/$name"
done

[ -d "$HOME/.codex" ] && link codex/AGENTS.md AGENTS.md "$HOME/.codex"
[ -d "$HOME/.gemini" ] && link gemini/GEMINI.md GEMINI.md "$HOME/.gemini"
for d in codex gemini/config; do
  [ -d "$HOME/.$d" ] && link skills/unattended skills/unattended "$HOME/.$d"
done

for l in "$DEST"/* "$DEST"/agents/* "$DEST"/skills/* "$DEST"/hooks/* "$HOME"/.codex/skills/*; do
  if [ -L "$l" ] && [ ! -e "$l" ]; then
    echo "broken link: $l -> $(readlink "$l")"
    drift=1
  fi
done

for d in "$DEST"/skills/*/; do
  name="$(basename "$d")"
  case "$name" in synced) continue ;; esac
  if [ ! -L "${d%/}" ]; then
    echo "local skill (not in claude-home): $name"
  fi
done

if [ "$CHECK" = 1 ]; then
  if [ -n "$(git -C "$REPO" status --porcelain)" ]; then
    echo "claude-home has changes that are not committed:"
    git -C "$REPO" status --short
    drift=1
  fi
  [ "$drift" = 0 ] && echo "claude-home: ~/.claude is linked and the checkout is clean"
  exit "$drift"
fi

[ -d "$BACKUP" ] && echo "claude-home: what was there before is in $BACKUP"
echo "claude-home: ~/.claude reads from $REPO"
