---
name: litematic-layers
description: Build a Minecraft litematic from the bottom up, one layer at a time. Backs up the original, replaces the file in the schematics folder with only its lowest layer, then adds one layer each time the user says "next". Use when the user names a litematic or schematic and wants to build it layer by layer, says "start layers on X", "just the bottom layer of X" or "build X from the bottom", or says "next", "next layer", "back", "layer 5" or "put the full schematic back" while a layer build is active.
disable-model-invocation: true
---

# Litematic layers

A script does all of the work. For each message from the user, do these steps:

1. Find the message in the table and run that one command.
2. Copy the output above the `---` line into your reply. Copy it exactly, with every block in the list. If there is no `---` line, copy all of the output.
3. Text below the `---` line is for you. Do what it says. Do not show it to the user.
4. Stop and wait for the next message.

## Commands

Put this before each command:

```bash
python3 ~/.claude/skills/litematic-layers/scripts/layers.py
```

| The user says | Command |
|---|---|
| the name of a schematic, such as slime farm | `start "slime farm"` |
| "next", "n", "next layer", "done with this layer" | `next` |
| "next 3", "3 more layers" | `next 3` |
| "back", "go back one" | `back` |
| "back 2" | `back 2` |
| "layer 7", "go to layer 7" | `goto 7` |
| "restart slime farm", "start over" | `start "slime farm" --restart` |
| "stop", "put it back", "full schematic" | `restore` |
| "put slime farm back" | `restore "slime farm"` |
| "where am I", "status" | `status` |

Example. The user says "next". Run:

```bash
python3 ~/.claude/skills/litematic-layers/scripts/layers.py next
```

If the user starts the skill with no name, ask: "Which schematic do you want to build?"

## Rules

- Run `next` one time for each "next". If you are not sure that it ran, run `status` first.
- Put the name of a schematic in double quotes. Use the user's words. The script finds the file, so do not search for it yourself.
- Use `--force`, `--new-version` or `--from-downloads` only when the text below `---` gives that command and the user has answered. These options can overwrite the user's work.
- An exit code other than 0 is normal when the script needs an answer. Do not repair anything, and do not edit the script.
- Do not edit, move or delete files in the `schematics` folder or the `litematic-layers` folder. The second folder has the only complete copy during a build.

## Answers to common questions

- The game does not show the new layer: click Reload in M, Loaded Schematics.
- Each step shows all the layers up to the current one, so the lower blocks stay visible.
- The script skips layers that have no blocks. The "height" number includes them.
- A block that hangs from the layer above needs that layer first. Place it later.
- The last layer puts the exact original file back.
- A build continues after the session closes. Use `start` with the same name.
- The schematic keeps its full size, so the placement does not move. Do not delete the placement between layers.
