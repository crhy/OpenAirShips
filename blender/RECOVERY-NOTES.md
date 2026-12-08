# AirShip crash recovery — 2026-09-14

## Recovered state

The interrupted work session was reconstructed from the surviving Codex thread history. The intended task was to clean up the Blender scene and label unlabelled or misleading sections. That session stopped immediately after obtaining a compatible Blender executable; no model edits had yet been made, so there was no unsaved edited scene to reconstruct.

No newer `.blend1`, autosave, `quit.blend`, or Blender crash file was found. `AirShip 2024.blend.zip` contains an exact byte-for-byte copy of `air ship 30-11-24.blend`.

The original remains untouched:

- File: `air ship 30-11-24.blend`
- Format: Blender 4.02
- SHA-256: `3f988689756b473c28d2375da253fcaf52b99f7f75c49ac34be98b857f509d3d`

The recovered working copy is:

- File: `AirShip - Recovered Clean.blend`
- Saved with: Blender 5.2 LTS
- Current SHA-256: `f7c726b64a2112b57f16a1118fd9eeeed062b4f1895094a0de1c932de91f12e0`

## Cleanup applied

The linked scene objects are grouped under a predictable hierarchy:

```text
Airship
├── 01 - Exterior Assembly
├── 02 - Interior Architecture
├── 03 - Aerodynamic Glazing
├── 04 - Scale Reference
│   ├── Scale Reference - Aya (Seated, Sun Deck)
│   └── Archived Character References (Hidden)
└── 05 - Lighting

Reference & Construction
├── Procedural Stair Studies
├── Empty Placeholders
└── Reference - Modern Spiral Stair Asset
```

Notable label corrections:

- `Cylinder` → `Airship - Complete Exterior`
- `Cylinder.009` → `Central Staircase - Main Spiral`
- `Cylinder.008` / `Cylinder.010` → `Central Staircase - Curved Segment A/B`
- `Circle.006` / `Circle.008` → `Stair Study - Procedural Helix A/B`
- `Empty.004` / `Empty.005` → matching array controllers
- Furnishings, characters, and lights now use consistent human-readable names.

The distant 384-element array experiments and their controllers were retained under `Reference & Construction`. The empty `Circle` mesh was retained and explicitly labeled as a placeholder. Nothing was deleted, transformed, or remeshed.

## Scale-reference pass

Only `Scale Reference - Aya (Seated, Sun Deck)` remains visible. It is naturally posed beside the deck chairs, making the intended human scale legible without cluttering the model. The other five character objects were moved into `Archived Character References (Hidden)`. That collection is disabled in both the viewport and renders, but remains recoverable in the file.

The scene is metric at a 1.0 unit scale. No global rescaling was applied because independent architectural and furniture measurements agreed before the furnishings were removed:

- Overall airship envelope: approximately 99.03 × 43.29 × 99.03 m
- Deck-chair height: approximately 0.70 m
- Bed length: approximately 2.04 m
- Repeated stair rises: approximately 0.13–0.15 m

The retained character's world-aligned bounds are approximately 0.29 × 1.13 × 0.66 m; these are seated-pose bounds, not a standing-height measurement.

## Furniture removal

The `03 - Furnishings` collection and all eight of its objects were removed from the working model: the three deck chairs, Gothic bed, sofa, coffee table, treasure chest, and chandelier. Their now-unused object geometry was also removed. The untouched original source file remains the recovery path for these assets.

## Aerodynamic glazing

Sixteen curved structural-glass panes were added in `03 - Aerodynamic Glazing`: eight identical upper-deck panes and eight identical, smaller lower-deck panes. Each row uses one linked master mesh, rotated around the craft in exact 45-degree increments. The pane surfaces are fitted to the hull's oblate-ellipsoid envelope, use smooth outward-facing normals, and carry 0.10 m of world-space structural thickness entirely inward so the exterior aerodynamic profile remains unchanged. A blue low-roughness transmissive glass material is assigned to all panes.

Automated checks confirmed all 16 panes, both shared-master relationships, inward Solidify offsets, outward normals, and a maximum fitted-surface equation error of `8.51e-8`.

## Verification

The cleaned copy was closed and reopened successfully after the glazing pass. Current datablock counts are:

- 51 objects
- 32 meshes
- 17 materials
- 35 objects linked into the active scene

## Existing missing textures

The source referenced 32 external images in an old `../Downloads/3d modelz/` tree. A filename scan under `/media/rhy/data` did not find those files. Most affected assets have now been removed from the working scene; Aya remains as the visible scale reference and as one hidden archived alternative.

The originally affected imported assets were:

- Aya character (2 image datablocks)
- Chandelier (5)
- Coffee table (4)
- Gothic bed (4)
- Deck chairs (9 duplicated links)
- Sofa (4)
- Treasure chest (4)

Automatic packing is disabled in the cleaned copy so Blender will preserve the unresolved paths without failing on save. Existing packed images remain embedded. Once the original texture folders are recovered, use **File → External Data → Find Missing Files** and point Blender at their common parent directory.

## Diagnostic previews

The `recovery_review/` folder contains neutral workbench renders of the complete exterior, installed staircase pieces, procedural stair studies, and the completed glazing from side and oblique inspection angles.
