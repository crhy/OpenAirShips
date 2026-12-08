# walk.md - Lvl_AirShip automated walk test (oas-u00)

Mode: collision-only capsule sweep in the commandlet. In-game Python driving is not reachable from the editor commandlet (world=None, no controller/pawn), so the task-permitted fallback is used: the foot is stepped along each route at ~0.5 m and each sample is probed for floor support (fall?) and for a head-on/ceiling block. A route is `reached` when every sample has floor and it does not fall; `nofloor` when any sample lacks floor; `fell` on a >1 m z-drop off a stair; `blocked` when every step is blocked.

| route | result | samples | nofloor | block | max z-drop | stair |
|-------|--------|---------|---------|-------|------------|-------|
| helix1_up | nofloor | 260 | 55 | 0 | 0.00 m | yes |
| helix2_up | nofloor | 260 | 54 | 0 | 0.00 m | yes |
| helix1_down | nofloor | 260 | 55 | 0 | 0.16 m | yes |
| main_ring | reached | 217 | 0 | 0 | 0.00 m | no |
| lower_ring | reached | 169 | 0 | 0 | 0.00 m | no |
| main_bays | nofloor | 526 | 3 | 35 | 0.00 m | no |
| lower_bays | reached | 331 | 0 | 27 | 0.00 m | no |
| sun_deck | reached | 6 | 0 | 1 | 0.00 m | no |
| egress | reached | 32 | 0 | 4 | 0.00 m | no |

## Per-route detail
- **helix1_up** - nofloor
  - lower deck -> sun deck along exported walk line 1
  - no floor at 55/260 samples, e.g. [[-2.36, 9.06, -12.66], [-3.06, 8.74, -12.4], [-3.67, 8.3, -12.26], [-7.82, 0.31, -9.88], [-7.51, -1.49, -9.2]]
- **helix2_up** - nofloor
  - lower deck -> sun deck along exported walk line 2
  - no floor at 54/260 samples, e.g. [[4.21, -7.21, -12.66], [4.9, -6.89, -12.4], [5.52, -6.45, -12.26], [9.67, 1.54, -9.88], [9.35, 3.34, -9.2]]
- **helix1_down** - nofloor
  - sun deck -> lower deck (down the spiral stair)
  - no floor at 55/260 samples, e.g. [[8.67, -3.19, 18.03], [7.44, -4.94, 18.03], [4.9, -6.89, 16.99], [3.92, -7.32, 16.56], [3.19, -7.55, 16.27]]
- **main_ring** - reached
  - main-floor circulation ring around the atrium (solid r=14-20 m, validate9)
- **lower_ring** - reached
  - lower-deck circulation ring around the atrium (solid r=10-12 m, validate9)
- **main_bays** - nofloor
  - spawn -> every main-floor bay via the ring (Arrival, Master, Quiet, Media, Bar)
  - no floor at 3/526 samples, e.g. [[-0.89, 16.75, -12.2], [-8.41, 13.85, -12.2], [0.23, -14.94, -12.2]]
  - blocked by {'Studio_-_Mic_Stands': 10, 'Media_-_Main_Sofa___sofa_03': 7, 'Studio_-_Desk': 7, 'Salon_-_Sofa___Sofa_01': 3, 'Salon_-_Flowers___anthurium_botany_01_a': 3}
- **lower_bays** - reached
  - lower ring -> every lower-deck bay (Library, Lounge, Bedroom One, Bedroom Two)
  - blocked by {'Lower_Deck_-_Circular_Interior_Wall': 15, 'Lounge_-_Sofa___sofa_03': 5, 'Library_-_Main_Sofa___sofa_03': 4, 'Bedroom_Two_-_Nightstand_1___ClassicNightstand_01': 3}
- **sun_deck** - reached
  - sun deck path; only 2 collidable ribbon points measured (validate6/7) - expect NOFLOOR
  - blocked by {'Central_Staircase_-_Main_Spiral': 1}
- **egress** - reached
  - Arrival bay -> ring -> spawn/PlayerStart (egress)
  - blocked by {'Salon_-_Flowers___anthurium_botany_01_c': 1, 'Salon_-_Flowers_Vase___brass_vase_01': 1, 'Salon_-_Flowers___anthurium_botany_01_a': 1, 'Salon_-_Sofa___Sofa_01': 1}

5/9 routes reached. Not all routes reached - see nofloor/blocked rows above.
Run time: 0.1 s.
