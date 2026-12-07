# Procedura (SpatiaOS/procedura) — does it fit OpenAirShips CAD, renders or the UE level?

Task c04, 2026-12-07. Research only: no CAD/generator code was touched, nothing was installed
system-wide (the one download went into the git-ignored `.build/`).

## Sources

- https://github.com/spatiaos/procedura — cloned to the git-ignored `.build/procedura`, commit
  `2bbbbcc` ("Replace README test runs with MCP release news", 2026-10-20 21:05 +0800). GitHub API
  at clone time: created 2026-08-27, last push 2026-10-20, **8 commits total, all by one author**
  (`Linyou`), 0 releases, 505 stars / 34 forks / 2 open issues (both questions: #2 paper setup
  2026-09-03, #5 mate gate 2026-10-01), MIT, TypeScript, 1,565 KB, project page + paper PDF at
  https://spatiaos.github.io/projects/procedura/.
- Its own README.md, docs/api.md (262 lines), docs/mcp.md (260 lines), AGENTS.md/CLAUDE.md,
  package.json (Bun ≥ 1.3, node ≥ 22, v0.1.0), mcp/server.py + mcp/profile.json,
  lib/assembly.scad, src/{pipeline,mesh,motion,render,scad,tools}, scripts/install-deps.sh.
- rhY's 2026-12-03 fact ("no description given; find out what it is"), so every claim below is the
  repo's own; the GitHub description is "Agentic 3D Modeling with Procedural Control — turns a text
  prompt into an editable parametric program, with optional per-part materials and articulation."
- `docs/research/forma.md` (c03) as the comparison baseline.

## What Procedura is (from README + source)

An **agentic pipeline that turns a text prompt or reference PNG into one editable OpenSCAD program**
(`final.scad`), building a single articulated prop part by part: plan the parts, draft each part as
SCAD, then a refine loop (render → critic → patch → gate, 2 LLM calls per cycle), optional
FDM-tuned mating features (`lib/assembly.scad`: `asm_peg`/`asm_socket` with chamfered
self-centring tips, bolt holes, snap tabs), a vision-call paint pass (per-part PBR, Blender Cycles
previews) and a motion stage (OpenUSD `.usda` + URDF + per-link meshes, physics-validated only in
Isaac Sim, which it never installs). Deliverables: `final.scad`, `final.obj`, `final_painted.*`,
Blender AO/PBR previews, `motion/`, a sealed `completion.json` and the full LLM trajectory.
**Every OBJ it writes is normalized to a unit bounding box, and `normalizeMeshInPlace`
(src/mesh/normalize.ts:32,102, `targetHalfExtent: 1.0`) rewrites the STL in place too** — mm
survives only in the `.scad` text, not in any shipped mesh.

Two transports: an API CLI (any OpenAI-compatible endpoint, `OPENAI_BASE_URL`/`OPENAI_API_KEY`,
per-stage model overrides) and, since 2026-10-20, an **MCP mode inside Codex/Claude Code**: the
server exposes exactly **2 tools** (`next_request`, `submit_artifact`, mcp/server.py) and the
host session's model does the generation while Procedura owns compiling, measuring, retrying and
stage order — no separate API key. Hard dependencies: a **Manifold-capable OpenSCAD** (it refuses
a CGAL-only build unless `PROCEDURA_ALLOW_CGAL_OPENSCAD=1`; their docs claim one `hull()` took
1774 s under CGAL vs 1.77 s under Manifold), **Blender** (~350 MB) for renders/paint, Bun for the
TypeScript pipeline. Their own tested MCP runs (Opus 5.5 via a custom gateway): 26-part buggy
4 h 57 m, 22-part rover 4 h 28 m; README: "Large models can take hours." Credits note the model
 plumbing borrows design ideas from opencode and openclaw (both MIT).

## Claims: confirmed / not found / contradicted

| Claim (the repo's own) | What the source/docs say | Verdict |
|---|---|---|
| "turns a text prompt into an editable parametric program" | `final.scad` is the deliverable; part-by-part draft + refine loop (docs/api.md:98-108, src/pipeline/*) | **confirmed** |
| "Run it inside Codex or Claude Code through MCP; uses the model in your current session; no separate model API key" | mcp/server.py: 2 tools, session transport, program owns gates; docs/mcp.md:5-13 | **confirmed in source**; their two test runs went through a custom gateway, not a subscription |
| "OpenSCAD must have the Manifold backend; hull() 1774 s CGAL vs 1.77 s Manifold" | docs/api.md:42-49; the 2026.12.07 snapshot we downloaded does have `--backend` with Manifold default (measured below) | their measurement, **not reproduced** (our test part is no `hull()`) |
| "Large models can take hours" | docs/mcp.md test table: 4 h 57 m / 4 h 28 m for 26/22-part props | **confirmed as their own runs** |
| "Physics checks need Isaac Sim; if missing the report says they did not run" | README:99-101, docs/api.md:37-40 (never auto-installed, account-gated) | **confirmed** (Isaac is not installed here) |
| "exports files for moving parts" (USD/URDF) | src/motion/usda.ts, urdf.ts — one object's articulation, per-link meshes | **confirmed**, but single-prop articulation only, not a scene/level export |
| "checks and improves the shape" | compile + connectivity gates, refine loop; "Submission is not acceptance" (mcp/server.py INSTRUCTIONS) | **confirmed** |
| glTF/glb export for game engines | zero export hits repo-wide; `.glb`/`.gltf` appear only as **import** in two Blender render scripts (scripts/_render_ao_blender.py:138, _render_parts_color_blender.py:116) for externally generated meshes (TRELLIS/Hunyuan/UltraShape) | **not found** |
| terrain / scene / level / set-dressing generation | no `terrain|meadow|vegetation|landscape|garden|grass` hit in src, prompts or docs | **not found** |
| STEP import/export | no STEP anywhere (the `.step` grep hits are `state.step`); OpenSCAD has no STEP writer | **not found** (impossible for the kernel) |
| reads .blend | Blender is used only as a rasterizer/painter via bpy scripts; no .blend reader | **not found** |

## Fit for OpenAirShips

| Use | Answer | Reason |
|---|---|---|
| (a) parametric CAD parts (exact mm, holes, pegs, STEP) | **no** | OpenSCAD is mesh CSG: circles are polygons (measured: a Ø5 mm hole at the scaffold's `$fn = 128` is a 128-gon, 0.0015 mm across the flats out of round — 7× better than Forma's 48-gon but still not analytic), there are no B-rep faces for rule 2's keep-out logic, no STEP at all, and Procedura rewrites every shipped .obj/.stl to a unit bounding box in place, so mm lives only in the `.scad` text. Its FDM peg/socket clearance library is conceptually near our pegs/holes, but our JOINT_CLEAR/AIR_KEEP/boss rules and the STEP↔STL cross-check in `Analysis/check_outputs.py` need B-rep + mm meshes. |
| (b) renders | **no** | Its Blender AO/PBR previews render models it builds; it cannot read .step/.FCStd and produces no hidden-line vector output. `CurrentModel/Analysis/render_views.py` stays. |
| (c) the Blender → glb → Unreal level | **no** | No glb export anywhere (glb is import-only for its render scripts), USD/URDF is single-prop articulation, no terrain/vegetation/set-dressing code, no .blend reading, unit-normalized meshes are the wrong scale for UE, no UCX collision hulls or lightmap UV2. Its tested cases are single props (rover, buggy) in 4.5–5 h runs, not levels. Our pipeline keeps Blender through our own scripts. |
| (d) letting Strata generate/edit geometry with fewer tokens | **no for our geometry** | The MCP surface is minimal (2 tools, ~1 KB instructions) and session-model mode needs no API key, but it delegates: the host agent writes OpenSCAD text while Procedura owns compile/gates/retries over hours. Our geometry is a 2,800-line CadQuery Python generator plus its checker ecosystem; adopting Procedura means re-expressing it in OpenSCAD and losing STEP and exactness. The repo publishes no token-savings benchmark to check (unlike Forma's table). |

Comparison with c03 (`docs/research/forma.md`, SKIP): same root cause — an agent-first **mesh**
tool with no B-rep, no .step/.blend reader and artifacts that do not survive our mm/STEP/UE
requirements. Differences: Forma at least shipped faceted STEP export, MCP geometry-edit tools
(`eval`/`inspect`/`tx`/`export`) and watertight mesh invariants usable as a small mesh gate, and is
active (3,869 stars, 56 issues); Procedura ships none of those, is a single author with 8 commits,
zero releases and dormant since 2026-10-20 (~7 weeks), and its only reusable find is the raw
OpenSCAD kernel underneath it.

## Measurements (this machine, 2026-12-07)

Environment: no `openscad`, `blender` or `bun` on PATH and no Flatpak for either. Downloaded the
newest OpenSCAD snapshot, `OpenSCAD-2026.12.07-x86_64.AppImage` (84,609,528 B — the docs say
"~30 MB"), from files.openscad.org into the git-ignored `.build/openscad-snap`; no FUSE, so
`--appimage-extract` + a wrapper script. `--help` confirms `--backend 'CGAL' (old/slow) or
'Manifold' (new/fast) [default]`. The full pipeline was **not** run: it needs Bun, Blender
(~350 MB) and hours of LLM generation, and gates must not depend on the Strata server.

Test part — the same one c03 used (20 mm cube, Ø5 mm through-hole, `$fn = 128` as in Procedura's
scaffold, src/render/parts_split.ts:81), compiled with raw `openscad -o cube-hole.stl`:

| | OpenSCAD 2026.12.07 (Manifold) | c03 baselines |
|---|---|---|
| time / RAM | **0.02 s wall** (rendering 0.003 s), peak RSS **65.4 MB** | Forma WASM 0.23 s / 80.8 MB; FreeCAD 2.0 s / 19.1 MB; CadQuery 1.2 s / 469.7 MB |
| solid | manifold, NoError, genus 1, 264 vertices / 528 facets, watertight | Forma 208 facets; FreeCAD/CadQuery exact B-rep solids |
| volume | 7,607.459 mm³ (+0.158 mm³ = 0.002 % over the exact 7,607.301 — the 128-gon hole) | exact 7,607.301 mm³ (FreeCAD, CadQuery) |
| Ø5 mm hole | 128-gon: vertices exactly r = 2.50000, across flats **4.998494 mm** (error 0.0015 mm; equals the analytic apothem×2) | Forma 48-gon, 0.011 mm out; FreeCAD/CadQuery analytic, exactly 5.000 |
| scale | bbox exactly [20, 20, 20] mm — raw OpenSCAD keeps mm; only Procedura's `normalizeMeshInPlace` destroys it | — |

So the kernel underneath Procedura is the fastest mesh compiler we have measured here — but it is
OpenSCAD's, not Procedura's, and a mesh compiler still cannot give us analytic circles, STEP,
B-rep keep-outs or glb scene output.

VERDICT: SKIP — Procedura is a single-author, release-less, ~7-weeks-dormant agentic OpenSCAD
builder for one articulated prop from a prompt/image (4.5–5 h runs, unit-normalized mesh
deliverables, no STEP, no glb/UE/FBX, no terrain or scene code), so it reaches none of the five
places we make geometry; if a fast mesh preview or coupon compiler is ever wanted, revisit the raw
Manifold OpenSCAD snapshot binary (0.02 s / 65 MB on the test part), not Procedura.