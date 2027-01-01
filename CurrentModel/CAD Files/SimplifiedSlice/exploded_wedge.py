"""Exploded wedge for the "Our Goal" video remaster (issue #27, scene 9).

Builds the 8T bench slice, cuts it into its five printable pieces, and spreads
them apart so the exploded view reads as: top-inner / top-outer / middle /
bottom-inner / bottom-outer, each pulled away from the next.

Run:
    OAS_VARIANT=8T OAS_SCALE=1 /home/rhy/.venvs/cadquery/bin/python exploded_wedge.py

Writes "airship pie slice 1026 exploded.step" next to this file.
"""
import os
import sys

os.environ["OAS_PIECES"] = "1"
os.environ.setdefault("OAS_VARIANT", "8T")
os.environ.setdefault("OAS_SCALE", "1")

import cadquery as cq
import airship_slice as oas

HERE = os.path.dirname(os.path.abspath(__file__))

# vertical gap between bands, radial gap for the outer shell pieces
GAP_Z = 80.0
GAP_R = 55.0

OFFSETS = {
    "middle":       (0.0, 0.0, 0.0),
    "top_outer":    (GAP_R, 0.0, GAP_Z),
    "top_inner":    (0.0, 0.0, GAP_Z),
    "bottom_outer": (GAP_R, 0.0, -GAP_Z),
    "bottom_inner": (0.0, 0.0, -GAP_Z),
}

s = oas.build()
print(f"slice: volume {s.Volume() / 1000:.2f} cm3, faces {len(s.Faces())}, valid {s.isValid()}")

pcs = oas.pieces(s)
print(f"pieces: {sorted(pcs.keys())}")

parts = []
for name in ("top_inner", "top_outer", "middle", "bottom_inner", "bottom_outer"):
    piece = pcs[name]
    dx, dy, dz = OFFSETS[name]
    moved = piece.translate((dx, dy, dz))
    bb = moved.BoundingBox()
    print(f"  {name:14} vol {piece.Volume() / 1000:6.2f} cm3  "
          f"valid {piece.isValid()}  "
          f"z {bb.zmin:.1f}..{bb.zmax:.1f}  x {bb.xmin:.1f}..{bb.xmax:.1f}")
    parts.append(moved)

exploded = cq.Compound.makeCompound(parts)
out_name = oas.slice_name() + " exploded"
out_path = os.path.join(HERE, out_name + ".step")
cq.exporters.export(exploded, out_path)
print(f"wrote {out_name}.step  volume {exploded.Volume() / 1000:.1f} cm3  "
      f"solids {len(exploded.Solids())}  valid {exploded.isValid()}")