# OpenAirShips Unreal Diagnostic Report

Date: 2026-05-28

## Scope

This is a static repository diagnostic for the first Unreal milestone in issue #8:

- identify why the current OpenAirShips Unreal work is not reproducible from this repository,
- document the concrete blockers to opening or repairing the level,
- define a clean migration target for a 30-90 second cinematic vertical slice,
- provide a handoff checklist for the next Unreal pass.

I did not launch Unreal Engine from this repository because the repo does not currently contain an Unreal project file or source level assets that can be opened directly.

## Repository Findings

The repository currently contains brand, CAD, print, PDF, website snapshot, and rendered video assets, but not a complete Unreal project.

Relevant findings:

- There is no `.uproject` file in the repository.
- There is no Unreal `Config/`, `Content/`, `Plugins/`, `Source/`, or `Saved/Logs/` tree.
- `CurrentModel/Unreal Level` is a text handoff file with two Google Drive links: one old Unreal level and one current Unreal level.
- `CurrentModel/Blender/2024 Google Docs Link` is also an external Google Drive link rather than a versioned `.blend` source file.
- `CurrentModel/CAD Files/airship pie slice 125.FCStd` is a real FreeCAD archive and can be used as a source model candidate.
- `CurrentModel/Print Files/PieSlice1224.stl` is a real binary STL and can be used as a mesh reference.
- Several `CurrentModel/OldFiles/*` model files are 2-byte newline-only placeholders and cannot be used for migration.
- The `vidz/` folder contains rendered MP4 references. These are useful for visual direction, but they are not editable Unreal source.

## Primary Blockers

### 1. Unreal Project Is External To Git

The most important blocker is that the active Unreal level is stored as a Google Drive link instead of a versioned project folder or release artifact. This prevents contributors from knowing:

- the Unreal Engine version,
- required plugins,
- missing asset paths,
- whether the project depends on Marketplace content,
- whether any source files are absent,
- whether the project fails because of hardware scalability, plugin load errors, corrupt assets, or a bad engine association.

### 2. No Engine Version Contract

Without the `.uproject` file, there is no `EngineAssociation` value. The cleanup pass needs one explicit target, otherwise each contributor may try a different Unreal version and produce incompatible migrations.

Recommended target: Unreal Engine 5.4 or 5.5, unless the existing Drive project already has a newer valid `EngineAssociation`.

### 3. No Asset Manifest

The repo has several useful assets, but no manifest that separates:

- source assets,
- generated/exported assets,
- cinematic reference renders,
- deprecated or broken files,
- external-only assets that still need to be pulled into version control or release storage.

This makes it hard to distinguish "missing plugin" from "missing source asset" during Unreal load failures.

### 4. Laptop Load Reliability Is Undefined

The issue mentions that the level does not load reliably on a laptop. The repository has no current Unreal scalability settings, derived data cache notes, target GPU/RAM profile, or low-spec fallback map. The cinematic pass should intentionally split "working editor project" from "high-end final render."

## Recommended Clean Project Shape

Use a new clean Unreal project instead of trying to keep repairing an unknown external state.

Proposed layout:

```text
Unreal/
  OpenAirShips.uproject
  Config/
  Content/
    OpenAirShips/
      Airship/
        Meshes/
        Materials/
        Blueprints/
      Environment/
        Sky/
        Hangar/
        Platform/
        Lighting/
      Cinematics/
        Sequences/
        Cameras/
      Maps/
        OAS_Diagnostic.umap
        OAS_VerticalSlice.umap
SourceAssets/
  FreeCAD/
  Blender/
  ReferenceVideos/
Deliverables/
  screenshots/
  video/
```

Keep heavy generated files out of normal Git history unless Git LFS is configured. If Git LFS is not used, attach the Unreal source zip to a GitHub Release and store a checksum in the repo.

## Recovery Checklist

1. Download the current Unreal level from the Google Drive link in `CurrentModel/Unreal Level`.
2. Inspect the `.uproject` file before opening it:
   - `EngineAssociation`
   - `Plugins`
   - any missing module names
   - project category/template
3. Open with the matching Unreal version first. Do not auto-upgrade before saving a backup copy.
4. If Unreal reports missing plugins, classify each plugin as:
   - built-in and safe to enable,
   - Marketplace/external and unavailable,
   - unnecessary for the vertical slice and safe to remove.
5. If the project opens but is slow, immediately create `OAS_Diagnostic.umap` with only:
   - one imported airship proxy mesh,
   - one sky/atmosphere setup,
   - one platform or hangar blockout,
   - one camera rail or Level Sequence.
6. If the project does not open, migrate only usable assets into a fresh UE 5.4/5.5 project and leave the old project read-only.
7. Export a current airship mesh from FreeCAD or Blender into FBX or glTF, then import into Unreal with scale documented.
8. Create three material tiers:
   - prototype clay material,
   - brushed metal/hull material,
   - emissive window/interior accents.
9. Create a low-spec editor profile:
   - disable hardware ray tracing,
   - use scalable Lumen or baked lighting for the editor map,
   - keep Nanite only for meshes that benefit from it,
   - use proxy meshes for the first cinematic pass.
10. Save screenshots and a short viewport capture before attempting a high-quality Movie Render Queue output.

## 30-90 Second Vertical Slice Direction

The fastest credible cinematic should avoid building a full world. Build one polished scene with strong composition:

- opening shot: airship silhouette emerging from cloud/sky,
- mid shot: pass over a clean platform or hangar deck,
- hero shot: exterior airship orbit with dramatic sunlight and subtle cloud motion,
- detail shot: window/interior glow or engine/duct detail,
- final shot: pull away into open sky with logo or project title optional.

This is more achievable than a large city/world scene and directly supports the project goal: a beautiful visual direction that can attract contributors.

## Files That Need Owner Confirmation

Before a full Unreal repair pass, the owner should confirm or provide:

- current Unreal project archive from Drive,
- expected Unreal Engine version,
- whether Marketplace assets are allowed,
- license status for every non-original asset,
- whether the cinematic should prioritize realism, stylized concept art, or technical build accuracy,
- target laptop spec that must load the project,
- preferred delivery format: GitHub Release zip, Git LFS, or external asset storage plus manifest.

## Recommended Immediate Next PR

After the Drive project is available locally, the next PR should add:

- `Unreal/OpenAirShips.uproject` or a release manifest with checksum,
- `docs/unreal-asset-manifest.md`,
- `docs/unreal-open-runbook.md`,
- one screenshot proving the diagnostic map opens,
- one known-good target engine version.

That would turn the project from an external-link handoff into a reproducible Unreal collaboration target.

## 2027-01-01 update (task xa8): measured state, fixed bugs, cleanup backlog

### The project is no longer external-only

- Live project: `/media/rhy/data/OpenAirShipsUE` - `Config/`, `Content/` (9.9 GB), `Scripts/`,
  `Saved/Logs/`, and `Lvl_AirShip_pre_f006..f015.umap` backups. `Content/AirShip/Lvl_AirShip.umap`
  is 12,143,389 bytes, modified Dec 8 (after the Sep 26 walk run in `Saved/Logs/walk.log`).
- Engine on this machine: UE 5.8.0-55116800+++UE5+Release-5.8 at
  `/media/rhy/data/Linux_Unreal_Engine_5.8.0` (the path `walk_airship.sh` uses). Comment probes
  elsewhere ran 5.8.3/5.8.4/5.9.
- `OpenAirShips.uproject` had `"EngineAssociation": ""` - the version contract this report asked
  for was still missing. Pinned to `"5.8.0"` (original kept as `OpenAirShips.uproject.pre-xa8`);
  the repo copy is now `blender/unreal/OpenAirShips.uproject`.
- Plugins (from the .uproject): ModelingToolsEditorMode (Editor only), GameplayStateTree,
  PythonScriptPlugin, EditorScriptingUtilities, Interchange, InterchangeEditor, InterchangeAssets;
  disabled: ConsoleVariables, ConcertSyncCore, ConcertSyncClient, MultiUserClient,
  DisasterRecoveryClient. No Marketplace plugin is required.

### Headless open - verified 2027-01-01 (-nullrhi commandlet)

`Lvl_AirShip` loads: world `Lvl_AirShip`, 5,770 actors - 5,236 StaticMeshActor, 58 PointLight,
17 SpotLight, 2 SkeletalMeshActor, 451 bare Actor, and one each of DirectionalLight,
SkyAtmosphere, SkyLight, PostProcessVolume, PlayerStart, VolumetricCloud. Evidence:
`blender/unreal/out/open_diag_xa8.json` (out/ is git-ignored; numbers recorded here).

Blockers found in the open log, all engine-side and non-fatal:

1. .NET host fxr directory missing (`Engine/Binaries/ThirdParty/DotNet/10.0/linux-x64/host/fxr`).
2. ONNX Runtime library missing (`libonnxruntime.so.1.24`, NNE plugin) - NNE runtimes unavailable.
3. ToolsetRegistry experimental plugin Python init ImportError (`cannot import name 'tests'`).
4. `ModuleNotFoundError: No module named '_distutils_hack'` - python init noise.
5. Project-side: `/Landmass/Landscape/BlueprintBrushes/...` references missing (the Landmass
   plugin binary mounts, its content does not). Warning only; the level loads.
6. From the Sep 26 game-mode run: LoadError `/Game/Characters/Mannequins/Materials/Manny/MI_Manny_02_New`
   - a FirstPerson-template mannequin material absent from Engine Templates/High. Irrelevant to
   the airship level; safe to ignore for the vertical slice.

The "will not load reliably on a laptop" claim is still untested: it needs rhY's target laptop.

### Bug reports from the issue comments - fixed in this task

- jordanchua07-glitch: `blender/unreal/walk_test.py` opened routes.json's absolute `helix_source`
  at import, so on any machine without that external file the whole run died with
  FileNotFoundError although only 3 of 9 routes use it. Fixed: lazy repo-first loading
  (vendored `blender/unreal/walk_lines.json`, 24 KB, copied from the live Scripts/), helix routes
  report `missing-lanes` instead of crashing, and `gen_routes.py` now writes a relative
  `helix_source`. Regression test `blender/unreal/test_walk_test.py`: the HEAD walk_test fails at
  import with FileNotFoundError; the fixed one passes 10/10.
- 016-ops: foliage was filtered AFTER the sweep, so a blocking prop ended the hit list and hid the
  wall/floor behind it (the two lower_bays nofloor misses at (6.06, -11.48)). Fixed: foliage actors
  now go into `capsule_trace_multi`'s ignore list in both `floor_support` and `step_block`, so hits
  continue past plants to the real surface.

### Cleanup backlog (in order)

1. DONE (xa8): pin the engine version, repo .uproject copy, vendored walk_lines.json.
2. DONE (xa8): portable walk input + foliage ignore list + regression test; walk baseline re-run.
3. Asset manifest for the 9.9 GB Content: original vs Marketplace/Quixel, license status (rhY).
4. Replace the Google Drive archives in `CurrentModel/Unreal Level` with a GitHub Release zip +
   checksum, or Git LFS.
5. Laptop reproduction: open on the target laptop, record GPU/scalability profile and what fails.
6. Baseline lighting pass + the 30-90 s recording (needs a GPU editor session; the paid visual pass
   starts once this contract exists, per the owner triage).

### Walk baseline after the fix

Re-run on UE 5.8.0 headless (full editor under xvfb, -nullrhi, walk_test's committed tick design
fired via a temporary Content/Python hook, deleted after): **9 routes, 8 reached, 0 fell** - same
as the December baseline. lower_bays is still nofloor at the same 2/331 samples at (6.06, -11.48),
so the foliage-ignore fix did NOT recover those two misses: at those samples the cause is not
post-sweep foliage filtering (016-ops's own "cause still open" stands). Only number that moved:
lower_bays blocks 33 -> 34 (Library sofa caught one sample more often, now that the trace passes
through plants). Evidence: `blender/unreal/out/walk.md` (committed) and walk.json (git-ignored),
run log CurrentModel/Analysis/build/xa8/walk5.log.

Harness note for future UE runs on this machine: the `-run=pythonscript` commandlet exits before
any slate tick and never builds the collision scene (every route reads nofloor), so walk_test's
tick design needs the normally-launched editor under xvfb with a Content/Python init hook.
