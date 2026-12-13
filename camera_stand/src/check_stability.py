"""Check each configuration's mass properties and how much camera it carries before tipping (mm, g).

Run: cad run camera_stand/src/check_stability.py
"""

import pathlib
import sys

import build123d as bd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from camera_stand import (  # noqa: E402
    BASE,
    ROD_20,
    ROD_25,
    ROD_45,
    SLEEVE_O,
    SLEEVE_O_BIG,
    stand_body,
)

DENSITY = 1.24e-3  # g/mm^3, PLA
CAM_X = 132.5      # camera centroid when glued flat on the far face (x = 130, ~5 mm thick)


def report(name, rod_len=0.0, sleeve_outer=SLEEVE_O):
    part = stand_body(rod_len, sleeve_outer)
    vol = part.volume
    com = part.center(bd.CenterOf.MASS)
    mass = vol * DENSITY

    bb = part.bounding_box()
    edge = BASE / 2                      # tipping edge in +X, 40 mm from the post axis
    margin = edge - com.X
    cap = mass * margin / (CAM_X - edge)

    print(f"{name}  height {bb.max.Z:6.1f} mm   sleeve {sleeve_outer:.1f} mm")
    print(f"  volume {vol / 1000:7.2f} cm^3   mass (PLA) {mass:6.1f} g")
    print(f"  CoG    ({com.X:6.2f}, {com.Y:5.2f}, {com.Z:6.2f}) mm")
    print(f"  margin to the +X edge {margin:6.2f} mm -> camera up to {cap:5.1f} g")
    for m_cam in (10.0, 25.0, 50.0):
        x = (mass * com.X + m_cam * CAM_X) / (mass + m_cam)
        print(f"    camera {m_cam:4.0f} g -> CoG x {x:6.2f} mm, stable: {x < edge}")


report("camera_stand_long    (75 cm, rod 450 + 2 big sleeves)", ROD_45, SLEEVE_O_BIG)
print()
report("camera_stand         (55 cm, rod 250 + 2 sleeves)", ROD_25)
print()
report("camera_stand_50      (50 cm, rod 200 + 2 big sleeves)", ROD_20, SLEEVE_O_BIG)
print()
report("camera_stand_compact (30 cm, 1 sleeve)")
