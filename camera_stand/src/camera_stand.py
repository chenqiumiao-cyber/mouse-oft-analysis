"""A 30 cm camera stand, cut at 20 cm, extended by interchangeable rods and slip-on sleeves (mm, +Z up).

parts
  lower   80 x 80 x 5 base + 10 x 10 post up to z = 200
  rod_200 10 x 10 x 200 extension  (20 cm kit)
  rod_250 10 x 10 x 250 extension  (25 cm kit)
  rod_450 10 x 10 x 450 extension  (45 cm kit)
  upper   post -> platform 135 x 10 x 5 (top), 20 mm drop at its far end
  sleeve     14.2 x 14.2 x 20 collar, 2 mm wall, bore 10.2
  sleeve_big 14.7 x 14.7 x 20 collar, 2.25 mm wall, same 10.2 bore (0.5 mm more edge)

configurations
  camera_stand         55 cm: lower + rod_250 + upper + 2 sleeves
  camera_stand_50      50 cm: lower + rod_200 + upper + 2 sleeve_big
  camera_stand_long    75 cm: lower + rod_450 + upper + 2 sleeve_big
  camera_stand_compact 30 cm: lower + upper + 1 sleeve

Assumptions settled with the person:
  * a rod goes between the two halves; each kit brings its own pair of sleeves.
  * the new sleeves are 0.5 mm larger on the outside only, so they still grip the 10 mm post.
  * every joint uses a 2 cm collar, 1 cm onto each side of the cut.
  * the platform is 13.5 cm long, overlapping the post top by 1 cm -> 12.5 cm cantilever.
  * the 2 cm drop is vertical, downward, flush with the platform end (one flat 10 x 25 mm face).
"""

import build123d as bd
from cad import model

BASE = 80.0      # 8 cm square base
BASE_T = 5.0     # 0.5 cm thick
POST = 10.0      # 1 x 1 cm post
TOTAL_H = 300.0  # 30 cm overall height, compact
ARM_L = 135.0    # 13.5 cm platform length
ARM_W = 10.0     # 1 cm wide
ARM_T = 5.0      # 0.5 cm thick
TAB_H = 20.0     # 2 cm drop at the platform end

CUT_Z = 200.0              # the stand is split here
UPPER_H = TOTAL_H - CUT_Z  # 100: the upper half's post + platform
ROD_20 = 200.0             # 20 cm extension rod
ROD_25 = 250.0             # 25 cm extension rod
ROD_45 = 450.0             # 45 cm extension rod

SLEEVE_H = 20.0     # 2 cm tall
SLEEVE_WALL = 2.0   # 0.2 cm thick
SLEEVE_GAP = 0.1    # clearance between the sleeve bore and the post, per side
SLEEVE_I = POST + 2 * SLEEVE_GAP        # 10.2 bore, both sleeves
SLEEVE_O = SLEEVE_I + 2 * SLEEVE_WALL   # 14.2 outside
SLEEVE_O_BIG = SLEEVE_O + 0.5           # 14.7 outside, bore unchanged


def lower_body():
    base = bd.Box(BASE, BASE, BASE_T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    post = bd.Pos(0, 0, BASE_T) * bd.Box(
        POST, POST, CUT_Z - BASE_T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    part = base + post
    part.label = "lower"
    part.color = "#5b6673"
    return part


def rod_body(length, z0=CUT_Z):
    part = bd.Pos(0, 0, z0) * bd.Box(
        POST, POST, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    part.label = "rod"
    part.color = "#7c8b99"
    return part


def upper_body(z0=CUT_Z):
    """Upper half with its post standing on z0 (its platform top is z0 + 100)."""
    post = bd.Pos(0, 0, z0) * bd.Box(
        POST, POST, UPPER_H - ARM_T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    top = z0 + UPPER_H
    # platform: far end at x = +130, inner end at x = -5 (1 cm over the post)
    arm = bd.Pos(-5 + ARM_L / 2, 0, top) * bd.Box(
        ARM_L, ARM_W, ARM_T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)
    )
    # drop at the far end: flush with the platform's end face at x = +130
    tab = bd.Pos(130 - ARM_T / 2, 0, top - ARM_T - TAB_H / 2) * bd.Box(
        ARM_T, ARM_W, TAB_H, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER)
    )
    part = post + arm + tab
    part.label = "upper"
    part.color = "#5b6673"
    return part


def sleeve_body(zc=CUT_Z, outer=SLEEVE_O):
    """Square collar round the post; `outer` is its outside edge length."""
    o = bd.Pos(0, 0, zc) * bd.Box(outer, outer, SLEEVE_H)
    i = bd.Pos(0, 0, zc) * bd.Box(SLEEVE_I, SLEEVE_I, SLEEVE_H + 2)
    part = o - i
    part.label = "sleeve"
    part.color = "#c2410c"
    return part


def stand_body(rod_len=0.0, sleeve_outer=SLEEVE_O):
    z_upper = CUT_Z + rod_len
    top = z_upper + UPPER_H

    kids = [lower_body()]
    if rod_len:
        kids.append(rod_body(rod_len, CUT_Z))
    kids.append(upper_body(z_upper))
    kids.append(sleeve_body(CUT_Z, sleeve_outer))              # rod/lower joint (or the cut)
    if rod_len:
        kids.append(sleeve_body(CUT_Z + rod_len, sleeve_outer))  # rod/upper joint

    asm = bd.Compound(children=kids, label="camera_stand")

    bb = asm.bounding_box()
    assert abs(bb.max.Z - top) < 1e-6, (bb.max.Z, top)
    assert abs(bb.min.Z) < 1e-6, bb.min.Z                      # sits on z = 0
    assert abs(bb.size.X - (130 + BASE / 2)) < 1e-6, bb.size.X  # 170 mm front to back
    assert len(asm.solids()) == len(kids), (len(asm.solids()), len(kids))
    return asm


@model
def camera_stand_50():
    """50 cm: lower + 20 cm rod + upper, joined by two larger sleeves."""
    return stand_body(ROD_20, SLEEVE_O_BIG)


@model
def camera_stand_long():
    """75 cm: lower + 45 cm rod + upper, joined by two larger sleeves."""
    return stand_body(ROD_45, SLEEVE_O_BIG)


@model
def camera_stand():
    """55 cm: lower + 25 cm rod + upper, two sleeves."""
    return stand_body(ROD_25)


@model
def camera_stand_compact():
    """30 cm: the plain cut stand, one sleeve."""
    return stand_body(0.0)


@model
def lower():
    return lower_body()


@model
def rod_200():
    return rod_body(ROD_20)


@model
def rod_250():
    return rod_body(ROD_25)


@model
def rod_450():
    return rod_body(ROD_45)


@model
def upper():
    return upper_body()


@model
def sleeve():
    return sleeve_body()


@model
def sleeve_big():
    return sleeve_body(CUT_Z, SLEEVE_O_BIG)


if __name__ == "__main__":
    camera_stand_long()
    camera_stand()
    camera_stand_50()
    camera_stand_compact()
    lower()
    rod_200()
    rod_250()
    rod_450()
    upper()
    sleeve()
    sleeve_big()
