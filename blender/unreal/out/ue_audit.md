# ue_audit.md - Lvl_AirShip Unreal-side audit (oas-u00)

Actors: 5754 (5236 static meshes, 0 with zero material slots), PlayerStarts: 1, kill-Z: -1048575.0 cm.
Hull bounds reference: Airship_-_Complete_Exterior (mesh Airship_-_Complete_Exterior_Mesh_002)
lighting: 77 light(s), mobility not queryable from Python - lightmap-UV check delegated to the Blender audit (check lightmap_uv)
Collision census: 110 walkable + 2344 blocking actors, 0 with collision disabled. Structural floors/decks 32x32-swept: 29 (0 zero-coverage); stairy 32x32-swept: 7 (3 zero-coverage). Avg structural coverage 615/29725 cells.
Collision method: is_collision_enabled() for every walkable/blocking actor, plus capsule-sweep coverage (r=5, half-height=5, complex) on structural floors/decks and stairy actors (32x32 grid + centre column). Keyword role matching also catches furniture/decor, and thin or ring geometry gives coarse-grid false negatives (measured in out/validate3..6.json: Sun_Deck_Path is a thin ribbon the 8x8 grid missed), so 32x32 is used and other walkable-labelled actors are not swept; per-actor blocking collision is verified by the walk-test route sweeps (out/walk.json), not per-actor here.

| check | critical | major | minor | total |
|-------|----------|-------|-------|-------|
| no_collision_walkable | 0 | 3 | 0 | 3 |

Severity: critical = breaks walking/collision, major = visibly wrong, minor = polish.

## Worst findings
- [major] no_collision_walkable:Central_Staircase_-_Curved_Segment_A - no collision surface: centre column + 32x32 grid sweep all miss
- [major] no_collision_walkable:Central_Staircase_02_-_Curved_Segment_A - no collision surface: centre column + 32x32 grid sweep all miss
- [major] no_collision_walkable:Gym_-_Pool_Steps - no collision surface: centre column + 32x32 grid sweep all miss
