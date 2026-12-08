# walk.md - Lvl_AirShip automated walk test (oas-u00)

Mode: collision-only capsule sweep in the commandlet. In-game Python driving is not reachable from the editor commandlet (world=None, no controller/pawn), so the task-permitted fallback is used: the foot is stepped along each route at ~0.5 m and each sample is probed for floor support (fall?) and for a head-on/ceiling block. A route is `reached` when every sample has floor and it does not fall; `nofloor` when any sample lacks floor; `fell` on a >1 m z-drop off a stair; `blocked` when every step is blocked.

| route | result | samples | nofloor | block | max z-drop | stair |
|-------|--------|---------|---------|-------|------------|-------|
| helix1_up | nofloor | 260 | 1 | 30 | 0.00 m | yes |
| helix2_up | reached | 260 | 0 | 33 | 0.00 m | yes |
| helix1_down | nofloor | 260 | 1 | 25 | 0.16 m | yes |
| main_ring | reached | 217 | 0 | 0 | 0.00 m | no |
| lower_ring | reached | 169 | 0 | 0 | 0.00 m | no |
| main_bays | reached | 526 | 0 | 35 | 0.00 m | no |
| lower_bays | nofloor | 331 | 2 | 34 | 0.00 m | no |
| sun_deck | reached | 6 | 0 | 0 | 0.00 m | no |
| egress | reached | 32 | 0 | 4 | 0.00 m | no |

## Per-route detail
- **helix1_up** - nofloor
  - lower deck -> sun deck along exported walk line 1
  - no floor at 1/260 samples, e.g. [[-4.02, 8.0, -12.24]]
  - blocked by {'Airship_-_Complete_Exterior': 11, 'Meandering_meadow_knolls_-_tile_path_reveal': 10, 'Main_Ceiling_-_Chalk_Plaster': 9}
- **helix2_up** - reached
  - lower deck -> sun deck along exported walk line 2
  - blocked by {'Airship_-_Complete_Exterior': 12, 'Meandering_meadow_knolls_-_tile_path_reveal': 11, 'Main_Ceiling_-_Chalk_Plaster': 10}
- **helix1_down** - nofloor
  - sun deck -> lower deck (down the spiral stair)
  - no floor at 1/260 samples, e.g. [[-4.02, 8.0, -12.24]]
  - blocked by {'Meandering_meadow_knolls_-_tile_path_reveal': 10, 'Main_Ceiling_-_Chalk_Plaster': 8, 'Airship_-_Complete_Exterior': 7}
- **main_ring** - reached
  - main-floor circulation ring around the atrium (solid r=14-20 m, validate9)
- **lower_ring** - reached
  - lower-deck circulation ring around the atrium (solid r=10-12 m, validate9)
- **main_bays** - reached
  - spawn -> every main-floor bay via the ring (Arrival, Master, Quiet, Media, Bar)
  - blocked by {'Studio_-_Mic_Stands': 10, 'Media_-_Main_Sofa___sofa_03': 7, 'Studio_-_Desk': 7, 'Salon_-_Sofa___Sofa_01': 3, 'Salon_-_Flowers___anthurium_botany_01_a': 3}
- **lower_bays** - nofloor
  - lower ring -> every lower-deck bay (Library, Lounge, Bedroom One, Bedroom Two)
  - no floor at 2/331 samples, e.g. [[6.06, -11.48, -15.37], [6.06, -11.48, -15.37]]
  - blocked by {'Lower_Deck_-_Circular_Interior_Wall': 7, 'Library_-_Main_Sofa___sofa_03': 6, 'Lower_Deck_-_Bedroom_One_Floor': 5, 'Lower_Deck_-_Lounge_Floor': 5, 'Bedroom_Two_-_Nightstand_1___ClassicNightstand_01': 3}
- **sun_deck** - reached
  - sun deck path; only 2 collidable ribbon points measured (validate6/7) - expect NOFLOOR
- **egress** - reached
  - Arrival bay -> ring -> spawn/PlayerStart (egress)
  - blocked by {'Salon_-_Flowers___anthurium_botany_01_c': 1, 'Salon_-_Flowers_Vase___brass_vase_01': 1, 'Salon_-_Flowers___anthurium_botany_01_a': 1, 'Salon_-_Sofa___Sofa_01': 1}

6/9 routes reached. Not all routes reached - see nofloor/blocked rows above.
Run time: 0.2 s.
