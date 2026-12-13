"""直角三棱锥 (trirectangular tetrahedron)，空心壳：壁厚 3 mm，从大斜面（朝上的面）掏空。

顶点处三条棱两两垂直，各 30 mm；大斜面是边长 30√2 ≈ 42.426 mm 的正三角形。
摆放：三个直角面朝下、顶点在下；大斜面朝上，掏空后顶面留一圈 3 mm 宽的平环托平板。

Check: cad model inspect "$ID"
"""

import build123d as bd

from cad import model

LEG = 30.0  # 三条互相垂直的棱长，mm
WALL = 3.0  # 壁厚 3 mm


def trirect_tetrahedron(leg: float, wall: float | None = None):
    """顶点在 z=0 朝下，大斜面在 z=高 处水平朝上；wall 给出时从大斜面掏空。"""
    circum = leg * (2 / 3) ** 0.5  # 底面外接圆半径 = a·√(2/3)
    height = leg / 3**0.5  # 顶点到底面的高 = a/√3

    apex = (0, 0, 0)
    top = [
        (0, circum, height),
        (-circum * 3**0.5 / 2, -circum / 2, height),
        (circum * 3**0.5 / 2, -circum / 2, height),
    ]

    def triangle(p, q, r):
        wire = bd.Wire(
            [bd.Edge.make_line(p, q), bd.Edge.make_line(q, r), bd.Edge.make_line(r, p)]
        )
        return bd.Face(wire)

    # 大斜面法向 +Z 朝外，三个侧面法向朝外
    solid = bd.Solid(
        bd.Shell(
            [
                triangle(top[1], top[2], top[0]),
                triangle(top[1], top[0], apex),
                triangle(top[2], top[1], apex),
                triangle(top[0], top[2], apex),
            ]
        )
    )

    assert len(solid.faces()) == 4, len(solid.faces())
    assert len(solid.edges()) == 6, len(solid.edges())
    assert abs(solid.volume - leg**3 / 6) < 1e-6, solid.volume
    assert abs(solid.area - (1.5 + 3**0.5 / 2) * leg**2) < 1e-6, solid.area
    lengths = sorted(round(edge.length, 6) for edge in solid.edges())
    assert lengths == [leg] * 3 + [round(leg * 2**0.5, 6)] * 3, lengths

    box3d = solid.bounding_box()
    assert abs(box3d.min.Z) < 1e-9, box3d.min.Z
    assert abs(box3d.size.Z - height) < 1e-6, box3d.size.Z

    if wall:
        top_face = [
            f for f in solid.faces() if abs(f.center().Z - height) < 1e-6 and f.normal_at().Z > 0.9
        ]
        assert len(top_face) == 1, len(top_face)
        shell = bd.offset(solid, -wall, openings=top_face)

        # 3 个外侧面 + 3 个内侧面 + 1 圈顶面平环
        assert len(shell.faces()) == 7, len(shell.faces())
        assert shell.volume < solid.volume * 0.75, shell.volume
        assert abs(shell.bounding_box().min.Z) < 1e-9
        assert abs(shell.bounding_box().size.Z - height) < 1e-6

        slanted = [f for f in shell.faces() if 0.3 < abs(f.normal_at().Z) < 0.9]
        assert len(slanted) == 6, len(slanted)
        slanted.sort(key=lambda f: -f.area)
        outer, inner = slanted[:3], slanted[3:]

        rim = [f for f in shell.faces() if f.normal_at().Z > 0.999]
        assert len(rim) == 1, len(rim)

        for face in outer:
            n = face.normal_at()
            mates = [
                f
                for f in inner
                if abs(
                    n.X * f.normal_at().X + n.Y * f.normal_at().Y + n.Z * f.normal_at().Z
                )
                > 0.999
            ]
            assert len(mates) == 1, len(mates)
            measured = face.distance_to(mates[0])
            assert abs(measured - wall) < 1e-6, measured
        solid = shell

    solid.label = "trirect_tetra"
    solid.color = "#7fb2d9"
    return solid


@model
def trirect_tetra():
    return trirect_tetrahedron(LEG, WALL)


@model(name="trirect_tetra_solid")
def trirect_tetra_solid():
    """同尺寸的实心版，方便对比材料。"""
    return trirect_tetrahedron(LEG)


if __name__ == "__main__":
    hollow = trirect_tetra()
    solid = trirect_tetra_solid()
    bb = hollow.shape.bounding_box()
    rim = [f for f in hollow.shape.faces() if f.normal_at().Z > 0.999][0]
    print(f"solid  {solid.shape.volume:8.1f} mm^3   area {solid.shape.area:8.3f} mm^2")
    print(f"hollow {hollow.shape.volume:8.1f} mm^3   area {hollow.shape.area:8.3f} mm^2")
    print(f"材料占外轮廓 {hollow.shape.volume / solid.shape.volume * 100:.1f}%")
    print(f"顶面平环 {rim.area:.3f} mm^2")
    print(f"bounds {bb.size.X:.4f} x {bb.size.Y:.4f} x {bb.size.Z:.4f} mm")
