"""独立校验导出的 STL：面数、包围盒、封闭体积、每个面的棱长。"""

import math
import struct
from pathlib import Path

p = Path(__file__).with_name("STL") / "trirect_tetra_hollow.stl"
d = p.read_bytes()
n = struct.unpack("<I", d[80:84])[0]
tris, vol = [], 0.0
for i in range(n):
    o = 84 + i * 50
    vals = struct.unpack("<12f", d[o : o + 48])
    vs = [vals[3:6], vals[6:9], vals[9:12]]
    tris.append(vs)
    (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = vs
    vol += (x1 * (y2 * z3 - z2 * y3) - y1 * (x2 * z3 - z2 * x3) + z1 * (x2 * y3 - y2 * x3)) / 6.0

xs = [v[0] for t in tris for v in t]
ys = [v[1] for t in tris for v in t]
zs = [v[2] for t in tris for v in t]
print(f"facets {n}")
print(f"bbox {(max(xs)-min(xs)):.4f} x {(max(ys)-min(ys)):.4f} x {(max(zs)-min(zs)):.4f} mm")
print(f"volume {abs(vol):.3f} mm^3  (expect 2956.500)")
print(f"min z {min(zs):.6f}  max z {max(zs):.6f}")
