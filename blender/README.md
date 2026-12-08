# Blender work — OpenAirShips

The AirShip's Blender scene and the Python scripts that build/audit/export it. The `.blend`
files themselves are **not** in this repo (each is 320–470 MB; too big for GitHub and they are
gitignored). They live outside git at `/media/rhy/data/OpenAirShipsBlender/`.

## What is where

| Path | Contents |
|------|----------|
| `blender/*.py` | The working build/edit/export scripts (flat). |
| `blender/archive/*.py` | Obvious one-off probe/utility scripts moved out of the way. |
| `blender/*.md` | Notes: `RECOVERY-NOTES.md` (crash recovery), `PUNCH_LIST_*` (issue punch lists). |
| `blender/*.txt` | Scan/dump outputs (`*_out.txt`, `dump_tree.txt`) kept as reference. |
| `blender/CURRENT` | One line: absolute path to the current master `.blend`. |
| `blender/audit/` | `ue_ready_audit.py` (read-only UE-readiness audit) and `render_views.py` (8 fixed cameras). |
| `blender/audit/out/` | Generated: `audit.json`, `audit.md` summary source, `views/*.png`. Gitignored. |

`.gitignore` (repo root) excludes `*.blend`, `*.blend1`, `*.fbx`, `renders/`, and
`blender/audit/out/` so no large binary or render ever gets committed.

## How to run a script headless

Blender is the Flathub app (5.3). Run a script against a `.blend` with:

```sh
flatpak run org.blender.Blender -b "<master.blend>" --python "<script.py>" -- <args>
```

- `-b` loads the master in background mode; `--python` runs the script; `--` separates script
  args (read via `sys.argv[sys.argv.index('--')+1]`).
- Example (Unreal chunk export): `flatpak run org.blender.Blender -b "$MASTER" --python export_for_unreal.py -- hull`
- One Blender process per job keeps memory bounded; a 300–470 MB scene expands to several GB RAM,
  so do not run many at once. GPU 0 is reserved for the Strata server — render on CPU.

## Naming rule for saved versions

Never overwrite the master. Save a new version **next to the original** as:

```
AirShip - <task id> <what>.blend
```

e.g. `AirShip - oas-b03 bar counter.blend`. The working master the scripts currently read/write is
recorded in `blender/CURRENT`. Keep at most a few of your own saved versions and delete older ones
you made; never delete files you did not make; keep >= 8 GB free on `/media/rhy/data`.

## Current master — IMPORTANT

The scripts and the Unreal export logs (Sep 2026) all read/write
`AirShip - Structural Complete.blend`, but **that file is missing from disk** (verified: not in the
directory, not in the trash, not anywhere on `/media/rhy/data`). The newest `.blend` that still
exists is `AirShip - Metric Scale.blend` (2026-09-17). `blender/CURRENT` records the best available
existing master; the lost `Structural Complete.blend` is flagged in the task notes.