"""Mouse light-dark box (black/white box), mm, +Z up, floor on z = 0.

45 x 27 x 27 cm acrylic box, split 2/3 light : 1/3 dark by a 5 mm divider with a
7 x 7 cm doorway at the floor; the dark room carries an opaque lid.

  x 0 -> 150   dark room  (black), lid on top
  x 150 -> 450 light room (white), open top
  walls and floor 5 mm, doorway 70 wide x 70 high through the divider
"""

import build123d as bd
from cad import model

OUT_L = 450.0   # 45 cm
OUT_W = 270.0   # 27 cm
OUT_H = 270.0   # 27 cm of wall
T = 5.0         # 5 mm acrylic wall / floor
DIV = 5.0       # divider thickness, split 2.5 / 2.5 between the two halves
PART_X = 150.0  # divider centre: dark 1/3, light 2/3
DOOR_W = 70.0
DOOR_H = 70.0
LID_T = 5.0


def _box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(
        x1 - x0, y1 - y0, z1 - z0
    )


def dark_body():
    """Dark room: floor, three walls and its half of the divider, with the doorway."""
    outer = _box(0, PART_X, -OUT_W / 2, OUT_W / 2, 0, OUT_H)
    cavity = _box(T, PART_X - DIV / 2, -(OUT_W / 2 - T), OUT_W / 2 - T, T, OUT_H)
    door = _box(PART_X - 20, PART_X + 20, -DOOR_W / 2, DOOR_W / 2, T, T + DOOR_H)
    part = outer - cavity - door
    part.label = "dark_room"
    part.color = "#2f3437"
    return part


def light_body():
    """Light room: floor, three walls and its half of the divider, open top."""
    outer = _box(PART_X, OUT_L, -OUT_W / 2, OUT_W / 2, 0, OUT_H)
    cavity = _box(PART_X + DIV / 2, OUT_L - T, -(OUT_W / 2 - T), OUT_W / 2 - T, T, OUT_H)
    door = _box(PART_X - 20, PART_X + 20, -DOOR_W / 2, DOOR_W / 2, T, T + DOOR_H)
    part = outer - cavity - door
    part.label = "light_room"
    part.color = "#e9ecef"
    return part


def lid_body():
    """Opaque lid over the dark room."""
    part = _box(0, PART_X, -OUT_W / 2, OUT_W / 2, OUT_H, OUT_H + LID_T)
    part.label = "dark_lid"
    part.color = "#2f3437"
    return part


def box_body():
    asm = bd.Compound(
        children=[dark_body(), light_body(), lid_body()], label="light_dark_box"
    )

    bb = asm.bounding_box()
    assert abs(bb.size.X - OUT_L) < 1e-6, bb.size.X
    assert abs(bb.size.Y - OUT_W) < 1e-6, bb.size.Y
    assert abs(bb.max.Z - (OUT_H + LID_T)) < 1e-6, bb.max.Z
    assert abs(bb.min.Z) < 1e-6, bb.min.Z
    assert len(asm.solids()) == 3, len(asm.solids())
    return asm


@model
def light_dark_box():
    return box_body()


if __name__ == "__main__":
    light_dark_box()
