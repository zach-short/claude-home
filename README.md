# claude-home

This repository keeps shared Claude Code instructions and skills in one place for local Macs and cloud sessions.

On a Mac, clone it to `~/Developer/zach-short/claude-home` and run the installer.

```bash
scripts/install.sh
```

The installer links the repository's instructions, references, hooks, agents and skills into `~/.claude`. Existing files are backed up under `~/.claude/backups/`. Check links without changing them with `scripts/install.sh --check`.

For cloud sessions, `scripts/cloud-setup.sh` copies the repository to `/root/.claude` and merges its hooks. Credentials, history, projects and machine-specific settings are not stored here.

[Configuration and hooks](REFERENCE.md)
