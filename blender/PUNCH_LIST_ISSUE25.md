# Issue #25 — Unreal Fixing Part 2 (crhy/OpenAirShips)

## Done (in Blender / UE scripts)
- [x] Crouch: C crouches, X stands (CharacterMovement can_crouch + `ke * Crouch` bindings)
- [x] Banisters: original stainless rails restored (glass removed — weight!)
- [x] Floor only on the floor: pipe skirts/sills back to their own finish; hull flat floor plating under the marble = marble (no white sawtooth gaps)
- [x] Jacuzzi: own teak surround (no floor marble)
- [x] Book textures: 87 Poly Haven book materials -> cover image on the 'cover' UV
- [x] Paintings: 14 warm spotlights, one per work (300 cd in UE)
- [x] Cushions/sofas shining = roughness-map read as metal -> metallic 0 where no metal map
- [x] Female models: Aya -> opaque; Sophia gloss map removed (UE rule)
- [x] Bottles glowing: bottle glass -> tinted glass; shower/balustrade glass -> window clear glass
- [x] RT memory warning: r.RayTracing.ResidentGeometryMemoryPoolSizeInMB=2048
- [x] Game controllers removed; knife block turned round; spoon on the board; kettle/board on the worktop
- [x] Crowbar, dining wine/goblets settled; lounge drinks table beside the side sofa with bottles/goblets on it
- [x] Theater (library screen) restored to full size
- [x] Bed + nightstands moved 1.25 m clear of the doorway (Bedroom One)
- [x] Bunk bed: long side on the core wall, ladder side facing the window
- [x] Car 3 m closer to the window
- [x] Library bookcases up to the thrust pipes (books, bust, horse, vase travel with them)
- [x] Chess table + chairs to the window
- [x] Studio: speakers in the bay corners; lazy cables into the mixer; new mic stands (tripod, boom, SM58-style); task chair; desk turned so the engineer faces the band; monitor/keyboard/mouse
- [x] Computer stations: crescent blades, flush and smooth to the pipe
- [x] Pipe drink rails: flat top into the pipe, tapered ends
- [x] Bar shelves/LEDs/counters smoothed (no jagged profile); LED materials lit in UE
- [x] Pool: steps up to the rim with handrails + ladder into the water
- [x] Plants into pipe/window corners
- [x] Sun deck: winding flagstone path round the whole ring meeting both stairwells; planters moved off it;
      realistic jungle trees (6-7.5 m) + realistic palms; pond water visible; grapes darker/glossy;
      grass blades cleared off the path; pear/palm lifted 1.8 m fixed and pear moved off the stair exit

## Still open
- [ ] Jungle valley terrain to match the reference photos (cliffs, forest, waterfalls) — big job
- [ ] Clouds in the valley (volumetric added; tune to low mist)
- [ ] Real grass on the sun-deck lawn
- [ ] Automated overlap / floating audit pass (pillows through sofas, things through walls, bathroom shard)
- [ ] Bed-frame leg texture; missing art on some paintings; partially invisible plant (check in UE)
- [ ] Armoire 'floating with wooden stuff under it' — check in UE (Blender shows it on the floor)
- [ ] Bar shelves taper back to the pipe at their ends
