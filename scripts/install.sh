#!/usr/bin/env bash
# Links this repository into ~/.claude, so that every Mac reads the same rules, skills, agents and
# hooks from one checkout. A change made on one Mac reaches the other with `git pull`.
#
# Usage: scripts/install.sh          link everything, and move what was there into a backup folder
#        scripts/install.sh --check  change nothing, and report what is not linked
#
# It never touches settings.json, credentials, projects, plugins or a skill that this repository
# does not hold.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP="$DEST/backups/claude-home-$STAMP"
CHECK=0
[ "${1:-}" = "--check" ] && CHECK=1
drift=0

# link <path in this repository> <path under ~/.claude>
link() {
  local src="$REPO/$1" dst="$DEST/$2"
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
    # A rename replaces the file in one step, so a running session never sees it missing.
    ln -s "$src" "$dst.tmp-$STAMP"
    mv -f "$dst.tmp-$STAMP" "$dst"
  else
    ln -s "$src" "$dst"
  fi
  echo "linked: $dst"
}

link CLAUDE.md CLAUDE.md
link rules rules
link reference reference
link agents agents
link hooks/personal-config hooks/personal-config
for f in "$REPO"/hooks/*.sh; do
  link "hooks/$(basename "$f")" "hooks/$(basename "$f")"
done
for d in "$REPO"/skills/*/; do
  name="$(basename "$d")"
  link "skills/$name" "skills/$name"
done

# A skill that lives only on this Mac is allowed, and it is reported so that it is a choice.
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
