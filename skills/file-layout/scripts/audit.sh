#!/bin/zsh
# Read-only audit of the home folder layout. Reports problems; changes nothing.
setopt null_glob
H="$HOME"
[[ -x /opt/homebrew/bin/brew ]] && path=(/opt/homebrew/bin $path)
issues=0
warn() { print -- "  - $1"; (( issues++ )); }

allowed_top=(Developer Services bin dotfiles Documents Downloads Desktop Library
             Movies Music Pictures Public Applications)

print "Top level of ~:"
for p in "$H"/*; do
  name=${p:t}
  (( ${allowed_top[(Ie)$name]} )) || warn "unexpected item: ~/$name"
done

print "Desktop and Downloads (should be empty):"
for d in Desktop Downloads; do
  for f in "$H/$d"/*; do warn "~/$d/${f:t}"; done
done

print "~/Developer (repos belong in ~/Developer/<org>/<repo>):"
for p in "$H/Developer"/*; do
  name=${p:t}
  [[ $name == sandbox ]] && continue
  if [[ ! -d $p ]]; then warn "loose file: ~/Developer/$name"
  elif [[ -d $p/.git ]]; then warn "repo with no org folder: ~/Developer/$name"
  fi
done

print "Globally installed packages (should be none):"
if command -v npm >/dev/null; then
  for g in ${(f)"$(npm ls -g --depth=0 --parseable 2>/dev/null | tail -n +2)"}; do
    [[ ${g:t} == (npm|corepack|pnpm) ]] || warn "npm -g: ${g:t}"
  done
fi
if command -v python3 >/dev/null; then
  for g in ${(f)"$(python3 -m pip list --user --format=freeze 2>/dev/null)"}; do
    warn "pip --user: ${g%%==*}"
  done
fi

print "Brewfile:"
if ! command -v brew >/dev/null; then
  warn "Homebrew not found"
elif [[ -f $H/dotfiles/Brewfile ]]; then
  brew bundle check --file="$H/dotfiles/Brewfile" --no-upgrade >/dev/null 2>&1 \
    || warn "Brewfile is missing packages that should be installed"
  extra=$(brew bundle cleanup --file="$H/dotfiles/Brewfile" 2>/dev/null | grep -v '^Would' | grep -v '^Run')
  [[ -n $extra ]] && warn "installed but not in Brewfile: ${extra//$'\n'/, }"
else
  warn "~/dotfiles/Brewfile not found"
fi

print ""
if (( issues == 0 )); then print "Layout is clean."; else print "$issues issue(s) found."; fi
