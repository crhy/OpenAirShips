# Forma (wrong-nebula/forma) — does it fit OpenAirShips CAD, renders or the UE level?

Task c03, 2026-12-03. Research only: no CAD/generator code was touched.

## Sources

- https://github.com/wrong-nebula/forma — cloned to the git-ignored `.build/forma`, commit
  `2634f25` (release v0.4.4), 62 commits between 2026-12-02 and 2026-12-04, GPL-3.0-or-later,
  3,869 stars / 317 forks / 56 open issues at clone time. 8 contributors, one of whom is
  `Cursor Agent <cursoragent@cursor.com>`; 17 commits carry a `Co-authored-by` trailer.
- Its own README.md, SKILL.md, AGENTS.md, llms.txt, docs/reference/*, docs/explanation/*,
  docs/{EXTENDED_BENCHMARK,VERIFICATION}_REPORT.md, contribute/forma-ue.md, ROADMAP.md, and the
  kernel source crates/forma-core/src/{import,export,scene}.rs.
- rhY's 2026-12-03 social-post facts (the claims under test), and our own pipeline logs in
  /media/rhy/data/OpenAirShipsUE/Scripts (Blender export logs) for the baseline.

## What Forma is (from README + source)

A **pure-Rust polyhedral (mesh) modelling engine**, not a B-rep CAD kernel and not a Blender
rewrite: double-precision (`f64`) triangle/polygon soup with watertight manifold invariants
(`MeshInvariants`), BVH boolean CSG, ring-preserving `bevel`, `shell`, crease-aware Catmull-Clark
`subsurf`, QEM `decimate`, `loft`/`pipe`/`thread`/`gear`/`text3d` primitives, and a declarative
pipe language (`Forma-Pipe`) with semantic edge/face selectors. Interfaces: native CLI, WASM+npm
(`forma-3d`), stdio MCP server (4 tools, 723 `o200k` tokens), opt-in HTTP server, GBNF grammar for
constrained decoding. Visuals: a zero-GPU software rasterizer (fixed 4 views Front/Right/Top/Iso,
~20–75 KB PNG in ~4 ms) and a dimensioned 3-view SVG blueprint.

- **B-rep?** No: no OCCT/analytic surfaces, no NURBS, no fillet/chamfer feature (only `bevel`),
  no constraint or feature tree. STEP is **export-only and faceted**: ISO 10303-21 AP214 with
  `PLANE`/`ADVANCED_FACE`/`MANIFOLD_SOLID_BREP` and every non-planar face triangulated
  (crates/forma-core/src/export.rs:719-931). There are no analytic cylinders in the file.
- **Formats in:** `.glb` (glTF 2.0), `.obj`, `.stl` only — hard-capped at 32 MB and 200,000 faces
  (crates/forma-core/src/import.rs:11-12). It cannot read `.step`, `.FCStd`, `.blend`, `.fbx` or
  `.usd`. Imported glTF keeps only `baseColorFactor`/`metallicFactor`/`roughnessFactor` PBR
  factors, not textures or UV edits.
- **Formats out:** `.glb` (scaled to metres, PBR + LSCM/triplanar UVs), `.step` (faceted), `.3mf`,
  `.stl`, `.obj`, `.svg`, `.png`, and `.blend` **only by driving a local Blender binary**
  (`BLENDER_BIN`) — the "Blender bridge" is a glTF→Blender conversion, not a .blend reader.
- **Agent API:** `forma eval/render/draw/spec`, `forma spec` (~485 tokens; measured 1,214 bytes),
  MCP `eval`/`inspect`/`tx`/`export`, JS/WASM `evalPipe`/`exportMesh`/`renderPng`, transactional
  rollback, and a ~100-token spatial diff (`WT`/`NM`/`B`/genus/`vol`/`bbox`/tags) after each eval.

## Claims: confirmed / not found / contradicted

| Claim (rhY 2026-12-03) | What the repo says | Verdict |
|---|---|---|
| "Blender rewritten in Rust" | README: a rewrite of **headless Blender's 3D mesh modelling + boolean + studio-preview workflow for agents**; polyhedral kernel, no B-rep/NURBS, no sculpting, no rigging/shape keys, no GPU or PBR renderer (a planned companion app), cannot read .blend | **contradicted** as "Blender rewritten"; confirmed only as "headless mesh-modelling + booleans + preview rewritten" |
| "1.1 MB" | Repo description "1.2 MB"; README "~1.7–1.8 MB native / ~0.8 MB WASM"; CONTRIBUTING "~1.3–1.8 MB" | **partly**: measured here — `wasm/forma.wasm` = 923,277 B (0.88 MB) and release `forma-linux-x86_64-musl.tar.gz` = 1,018,092 B (1.02 MB **compressed**); the uncompressed native binary is their 1.7–1.8 MB. So 1.1 MB ≈ the download, not the binary |
| "800x smaller" | README: "**~530×** smaller" vs the 953 MB Blender stack | **contradicted** by their own README (530×); 800× only if you divide 953 MB by the 1.2 MB compressed figure |
| "77x faster" | README table: cold-start **eval + .glb export** 1,306.8 ms (stock headless Blender 5.3 `bpy`) → 16.9 ms = "~77×–89×"; their VERIFICATION_REPORT gives 18.83 ms vs 947.5 ms = "**50×**" | **confirmed as their own measurement** of that one task (CLI cold start + eval + strict check + .glb export), but their two reports disagree (50× vs 77×) and nothing was reproduced here (no Blender on this machine) |
| "100x less RAM" | README: peak RSS 223 MB → ~6–14 MB = "**~16×–36×** less RAM"; the string 100× appears nowhere | **not found / contradicted** |
| "saves up to 15.5x tokens" | README aggregate: 294,661 → 84,551 completion tokens = "**3.49× fewer** (up to 15.5×)"; the 15.47× row is `mistral-large-4-0`, footnote: *1 paired task before the provider returned HTTP 400* | **confirmed as a headline "up to"**, but it is n=1; typical rows are 2–6×, aggregate 3.49×. All of it is their own LLM-API benchmark (12 models / 9 labs, 2026-12 releases), not reproducible here |
| "made by agents, for agents" | `Cursor Agent` author commits, 17 `Co-authored-by` trailers, SKILL.md + llms.txt + GBNF grammar + 723-token MCP surface | **confirmed** |
| "open source, skill.md included" | GPL-3.0-or-later LICENSE, SKILL.md at the repo root | **confirmed** |
| pass rate 79.1% → 95.5% (their README, not rhY's post) | their own 12-model benchmark, verified with trimesh+scipy | self-measured, **not checked** |

## Fit for OpenAirShips

| Use | Answer | Reason |
|---|---|---|
| (a) replace/help with the CadQuery parametric parts (exact mm, holes, pegs, keep-outs, STEP for print) | **no** | Mesh kernel: circles are polygons (measured: a Ø5 mm hole is a 48-gon — vertices at exactly r = 2.500 but only 4.989 mm across the flats, 0.011 mm error), no constraint/feature tree, cannot import STEP, and its STEP export is a faceted planar-face solid. Rule 2 (no cut boundary within 0.05 mm of an existing face) needs B-rep faces; Forma has none. |
| (b) replace `CurrentModel/Analysis/render_views.py` renders | **no** (possible extra) | It cannot read STEP/FCStd at all, and its renderer is fixed Front/Right/Top/Iso with no close-up boxes and no hidden-line vector from a B-rep. It could only render a converted mesh, and far cheaper (4 ms vs ~23 s/view measured below). |
| (c) mesh checks on exported STL | **no** for our release parts | Its strict invariants (`WT`/`NM`/`B`) are exactly the right shape for a fast mesh gate, but import is capped at 32 MB / 200,000 faces and our CR-10 Pro STLs are 254,460 facets (f173) / 301,962 facets (f171). It runs no wall/DFM/self-intersection checks either — `forma-print` is an unimplemented blueprint. `Analysis/check_outputs.py` and the CAD gate stay. |
| (d) agent token cost when Strata edits geometry | **yes, but not for our geometry** | 1,214-byte language spec, 723-token MCP surface, ~100-token spatial diff, and a 110-byte Forma-Pipe script for the test part — genuinely cheap, and their 3.49× token claim is plausible in that direction. But the Forma-Pipe language has no way to express our lattice/keep-out/joint maths; our geometry lives in a 2,800-line Python generator that CadQuery can already edit. |
| (e) the Blender → glb → Unreal level pipeline | **no** | It cannot open .blend (it only *writes* .blend by shelling out to Blender, so Blender stays in the loop). It loads .glb only in the native build — filesystem import is disabled in the WASM/npm build (measured: "filesystem import disabled in sandboxed mode") — and the 32 MB / 200k-face cap is below every part: airship_valley 6.8 MB, hull 58 MB, lower1 921 MB, main 1.2 GB. Imported meshes keep PBR factors but no textures, no UV or scene-graph editing, and there is no FBX/USD, no UCX collision hulls, no lightmap UV2 (forma-ue: blueprint, not implemented). |

## Measurements (this machine, 2026-12-03)

Environment note: no `cargo`/`rustc` here, and a Rust toolchain would push a root filesystem that
is already at 100 % (3.6 GB free); nothing was installed system-wide. So the **native build was not
attempted**, and the published WASM engine was run instead — `wasm/forma.wasm` (923,277 B) driven by
the repo's `bin/forma.mjs` on node v24.22.3, which is the same kernel over the documented npm path.

| Test | Forma (WASM) | Our tooling |
|---|---|---|
| 20 mm cube with a Ø5 mm hole → STL + 4-view PNG | internal 14.8–19.5 ms; node wall 0.23 s; peak RSS 80.8 MB (node + WASM heap); 208 facets, 10,484 B; trimesh: watertight, volume 7,608.421 mm³ | FreeCAD 1.1.4 headless: 0.010 s of cut+export (2.0 s flatpak wall), 19.1 MB, 7 B-rep faces, exact volume 7,607.301 mm³; CadQuery 2.8: 1.2 s wall, **469.7 MB**, exact volume 7,607.301 mm³ |
| hole geometry | 48-gon: r = 2.500 vertex-to-vertex, 4.989 mm across the flats | analytic cylinder, exactly 5.000 mm |
| fixed-view render | 4-view PNG 15 KB inside the same eval (~4 ms claimed) | `render_views.py` (unmerged c02 branch) on the 29 MB 4T-left STEP: 93.3 s wall / 648 MB for 4 of 6 views, then `Bnd_Box is void` on the close-up crop (that script's close-ups are tuned for CR10Pro at 1.41) |
| import a UE level part (.glb) | **impossible here**: WASM blocks filesystem import and exports no asset API (18 wasm exports, none for assets); native import would be capped at 32 MB / 200,000 faces, below every airship_*.glb | Blender did the real work: /media/rhy/data/OpenAirShipsUE/Scripts/export_lower1.txt — "Finished glTF 2.0 export in 37.95 s", "EXPORTED lower1 objects 214 921.2 MB 38s" |
| headless Blender baseline | could not run: **no Blender on this machine** (no `org.blender.Blender` in `flatpak list`, no binary). rhY's fact says Blender 5.3; the export logs say "Blender 5.2.0 LTS (hash fbe6228777e7)" | — |

Provenance caveat: the repository is ~36 hours old with 3,869 stars, 317 forks and mostly
agent-authored commits; its release binaries are unverifiable here (we ran only the WASM module, in
node). Its numbers are its own benchmarks; only the size and WASM behaviour above were measured by
us. GPL-3.0 is not a blocker for this repo (WhitePaper LICENSE is already GPLv3).

VERDICT: SKIP — Forma is a capped (32 MB / 200k-face) polyhedral mesh engine with a faceted-only
STEP and no .blend/.step reader, so it cannot touch our parametric B-rep parts, our 254k–302k-facet
print STLs, or the multi-GB .blend→glb→UE pipeline; its agent-token savings are real but apply to
geometry we do not model that way. Re-check only if a small (< 200k-facet) mesh preview or a fast
watertight gate for tiny print pieces ever wants a 4 ms renderer.
