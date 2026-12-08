# Issue #24 — Things to Fix in the Unreal Level (crhy/OpenAirShips)

Status: [ ] open  [~] in progress  [x] done. Screenshots: scratchpad issue24/01-28 (from the issue).

## Access / walkability
- [x] Stairs to the sun deck (cross-rails removed; foliage walk-through in UE; 8 tunnel lights) — verify in UE
- [x] Ground beneath the airship flat and walkable — 'Wailau - Landing Meadow' (250 m flat field, beach falloff)
- [x] Giant library screen: 9.6 m floor-to-ceiling wall -> 3.6 x 2.3 m cinema screen, walkways each side
- [x] Indoor plants to the window line (r 24.9) and seated (2 were sunk 13 cm); over-lit = sheen, fixed

## Materials / lighting (UE conversion)
- [x] Cushions / plants glow + washed-out rugs = glTF sheen at 1.0 -> sheen off (21 materials)
- [x] Bottles glow = transmission -> tinted translucent master (22 materials); Aya figure opaque
- [x] Sun deck / garden white = procedural Blender materials -> representative colours (procedural_colors.json)
- [x] Hull faceting = coarse Nanite fallback under ray tracing -> r.RayTracing.Nanite.Mode=1 + full fallbacks
- [x] Washer/dryer doors smoky glass; shower/balustrade tinted clear
- [x] Jacuzzi / bath marble: world box-projected UVs, 1 tile/m (620 faces)
- [x] Ceilings uniform: all deck ceilings -> 'Ceiling - Gloss White' (satin, roughness 0.2)
- [x] Drop ceiling lights: 48 Poly Haven modern pendants with warm lights (every bay, both decks, lower hub)
- [x] Lower-deck ceiling slits filled (3,877 cells); main deck had none

## Geometry
- [x] White floor wedges at the thrust pipes = hull skirt faces -> deck marble + floor UVs (181 m2)
- [x] Banisters match: spiral-stair stainless balusters -> continuous glass balustrade + brushed-steel rail (same as stairwell), gap at the main-floor step-off
- [~] Window bottoms: no see-through gap in the geometry (ray sweep both decks, 0 leaks) — recheck in UE with clear glass
- [x] Vessel basins were sunk 9 cm into the vanity -> on top; old spike/wall mixers -> chrome goosenecks
- [x] Picture wall moved OFF the central column onto the lower-hub wall (18 groups, each re-hung on the concave wall)
- [x] Armoire: sits on the floor (2-19 mm); contents are internal shelves — recheck in UE
- [x] Computer desks rebuilt flush to the pipe flank (0 mm), front edge one clean arc
- [x] Bar LEDs: were 4 cm proud of the shelf fronts -> tucked under (both bars)
- [x] Bust on top of the west bookcase (scaled 0.8 to clear the ceiling)

## Content (models in ~/Downloads)
- [x] Beds: FORSSA in Bedroom One + Master Suite, bunk bed in Bedroom Two; nightstands; armchair pair + side table facing the view on the other side
- [x] Gym: procedural stand-ins replaced — Weight Room Set 1 (power rack + bench), Set 2 (dumbbells/kettlebells), boxing bag hung from the ceiling
- [x] Music room: control desk + Mackie mixer (CC-BY-NC-SA!) + 2 monitors; 4 corner speakers aimed at the bay centre; 3 boom mic stands; floor cables to the desk
- [x] Workbench 1.8 -> 2.6 m (to 5 cm off the wall); 3D printer on the new stretch
- [x] Bottles: 44 shelf spots on both bars -> labelled bottles from "Bar with bottles" (5 shapes)
- [x] Books: 1,346 box books -> real textured Poly Haven books fitted to each slot, spines out
- [x] Kitchen dressed: kettle, cutting board + spoon, knife block, enamel pot on the hob, fruit bowl with bananas/apples, salt & pepper
- [x] Hub mudroom on the 315 span: 2 coat trees + coats, rubber boots, 2 bicycles, boogie-board rack, skateboards
- [x] Hub gallery: 14 works on the core wall inner face, two per span, eye level
- [x] Outside: 390 trees (jungle ring round the meadow, 260 across the valley floor, 60 beach palms); terrain normals fixed; volumetric clouds; glossy ocean; animated waterfalls + mist
- [x] Sun-deck pond: bed was ABOVE the water -> restacked (bed 17.80, water 17.995, lilies floating)
