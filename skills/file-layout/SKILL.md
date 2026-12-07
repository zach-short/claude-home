---
name: file-layout
description: Enforces Zach's file layout on both Macs (the MacBook and the Mac mini). Use BEFORE creating, cloning, downloading, or moving any file or folder in the home directory (~), before installing software or language runtimes, when setting up a service or background job, and whenever the user asks to tidy, clean, audit, or check a Mac's file structure. Decides where things go (~/Developer, ~/Services, ~/bin, ~/dotfiles) and what must never be installed globally.
---

# Mac file layout

Both Macs use one layout, so a path that is right on one is right on the other. The Mac mini
runs nearly 24/7, mostly headless, plus Lunar Client. The MacBook is the machine I sit at.
`~/Developer/zach-short/library/machines.md` says which repositories live on which Mac and
where the MacBook still differs. Everything lives in a predictable place. Follow these rules
for every file you create, clone, download, or move, and apply them without being asked.

## The layout

```
~/
├── Developer/              # ALL code
│   ├── <org-or-client>/    #   grouped by who it's for (lowercase-kebab)
│   │   └── <repo>/         #   one folder per repo, same name as the repo
│   └── sandbox/            # throwaway experiments; anything here may be deleted
├── Services/               # long-running things this Mac hosts
│   └── <service>/          #   compose.yml, .env, data/, logs/ — self-contained
├── bin/                    # personal scripts (on PATH via ~/.zprofile)
├── dotfiles/               # git repo: Brewfile, shell config, gitconfig, etc.
├── Documents/              # real documents only (no code, no installers)
├── Downloads/              # temporary inbox — keep it empty
└── Desktop/                # keep it empty
```

## Where does it go?

| Thing | Location |
|---|---|
| Cloned repo / new project | `~/Developer/<org>/<repo>` |
| Quick experiment, scratch code | `~/Developer/sandbox/<name>` |
| Docker Compose stack, database, bot, anything always-on | `~/Services/<service>/` |
| Service logs and data | inside that service's folder (`logs/`, `data/`) — never scattered |
| Reusable shell script | `~/bin/<name>` (executable, no extension needed) |
| Background job | launchd plist in `~/Library/LaunchAgents/` named `com.zach.<name>.plist`, pointing at a script in `~/bin` or a service in `~/Services` |
| Shell/git/tool config | the real file in `~/dotfiles/`, symlinked to where the tool expects it |
| Downloaded installer, archive, one-off file | `~/Downloads` only while in use, then delete or move it |
| Lunar Client / Minecraft | leave in `~/.lunarclient` as the launcher manages it — don't reorganize |

If `<org>` is unclear, ask the user once rather than guessing; don't put repos directly
in `~/Developer/` without an org folder (except `sandbox/`).

## Installing software

- **Apps and CLI tools:** `brew install` / `brew install --cask` only. No random `.dmg`
  or `curl | sh` installers when a Homebrew formula exists.
- **After any brew install or uninstall:** run
  `brew bundle dump --file=~/dotfiles/Brewfile --force` so the Brewfile stays accurate.
- **Never install language packages globally.** No `npm install -g`, `pip install`
  outside a venv, `sudo gem install`, or `cargo install` of project deps. Instead:
  - Language versions: `mise` (per-project `.mise.toml`)
  - Python: `uv` (project venv, or `uv tool install` for CLIs)
  - Node: project-local `pnpm`/`npm` deps; `npx`/`pnpm dlx` for one-off CLIs
- **Never `sudo` to write into `/usr/local`, `/opt`, or system folders** to make
  something work. Find the user-level way.

## Hard rules

1. Nothing new at the top level of `~` besides the folders above. Tool-managed
   dotfolders (`~/.config`, `~/.docker`, `~/.lunarclient`, etc.) are fine.
2. Don't leave files on the Desktop or in Downloads after the task is done.
3. Every service is fully contained in its own `~/Services/<service>/` folder so
   removing it is a single `rm -rf` of that folder (plus its launchd plist, if any).
4. Secrets go in that project's or service's `.env` (git-ignored), never in
   `~/dotfiles` or `~/bin`.
5. Don't move or delete existing user files to "fix" the layout without asking —
   report what's out of place and propose the move.

## Auditing

When asked to check, clean, or tidy the Mac — or after a task that created files
outside a project — run:

```bash
~/.claude/skills/file-layout/scripts/audit.sh
```

It only reports; it never moves or deletes anything. Show the user what it found and
propose specific moves, then make them only after they agree.
