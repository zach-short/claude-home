#!/usr/bin/env python3
"""Compare ~/.claude/settings.json on this Mac with settings.base.json.

With no flag it prints what is missing and changes nothing. With --write it adds the missing
entries and keeps a backup next to the file. It only adds. It never removes an entry, never
changes a value that is already set, and never reads or writes the permission rules, the auto
mode text, the model or the environment variables.
"""
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(os.path.dirname(HERE), "settings.base.json")
TARGET = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR", os.path.expanduser("~/.claude")), "settings.json")
NEVER = {"permissions", "autoMode", "model", "env"}


def command(hook):
    return hook.get("command") or hook.get("prompt") or json.dumps(hook, sort_keys=True)


def has_hook(settings, event, matcher, hook):
    for group in settings.get("hooks", {}).get(event, []):
        if group.get("matcher", "") != matcher:
            continue
        if any(command(h) == command(hook) for h in group.get("hooks", [])):
            return True
    return False


def main():
    write = "--write" in sys.argv[1:]
    base = json.load(open(BASE))
    settings = json.load(open(TARGET))
    added, differs = [], []

    for key, value in base.get("set", {}).items():
        assert key not in NEVER
        if key not in settings:
            settings[key] = value
            added.append("set %s" % key)
        elif settings[key] != value:
            differs.append("%s is set to another value here, left as it is" % key)

    for event, groups in base.get("hooks", {}).items():
        for group in groups:
            matcher = group.get("matcher", "")
            for hook in group.get("hooks", []):
                if has_hook(settings, event, matcher, hook):
                    continue
                new_group = {k: v for k, v in group.items() if k != "hooks"}
                new_group["hooks"] = [hook]
                settings.setdefault("hooks", {}).setdefault(event, []).append(new_group)
                added.append("hook %s [%s] %s" % (event, matcher, command(hook)[:70]))

    for key in ("enabledPlugins", "extraKnownMarketplaces"):
        for name, value in base.get(key, {}).items():
            if name not in settings.get(key, {}):
                settings.setdefault(key, {})[name] = value
                added.append("%s %s" % (key, name))
            elif key == "enabledPlugins" and settings[key][name] != value:
                differs.append("plugin %s is %s here, left as it is" % (name, settings[key][name]))

    local = []
    for event, groups in settings.get("hooks", {}).items():
        for group in groups:
            for hook in group.get("hooks", []):
                if not has_hook(base, event, group.get("matcher", ""), hook):
                    local.append("%s [%s] %s" % (event, group.get("matcher", ""), command(hook)[:70]))

    print(TARGET)
    for line in added:
        print("  + " + line)
    for line in differs:
        print("  ! " + line)
    for line in local:
        print("  local hook, not in the base: " + line)
    if not added:
        print("  nothing to add")
        return 0
    if not write:
        print("%d entries would be added. Run with --write to add them." % len(added))
        return 0
    backup = "%s.bak-before-base-%s" % (TARGET, time.strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(TARGET, backup)
    tmp = TARGET + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(settings, fh, indent=2)
        fh.write("\n")
    os.replace(tmp, TARGET)
    print("  backup: " + backup)
    print("%d entries added. A new session reads them." % len(added))
    return 0


if __name__ == "__main__":
    sys.exit(main())
