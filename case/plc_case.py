"""Parametric DIN-rail case for home_plc, S7-1200 style.

Run headless (writes case/build/):
    freecadcmd -c "exec(open('case/plc_case.py').read())"
or open it in FreeCAD as a macro (Macro > Macros... > plc_case.py): the parts
are then also shown in a new document.

Axes: X along the DIN rail (width), Y up in the cabinet (height),
Z out of the cabinet (depth). Z = 0 is the back face resting on the rail.

Profile seen from the side (S7-1200 style):

        Y
        ^      top door (hinged at the top edge, covers the top terminal row)
   55 --+---------+
        | channel |__ SMA on the top face of the hump
   33 --+         |  \\
        |         |   ) curved front (R_FRONT)
        |  CPU    |   )  LEDs, RUN/STOP, label
  -33 --+         |  /
        | channel |-- RJ45 (+ USB-C) on the bottom face of the hump
  -55 --+---------+
        0   ZS   ZD   D  -> Z

Parts: base (back tray with DIN-rail hooks, holds the I/O board),
cover (front shell), top and bottom doors, DIN latch slider.
The base and cover snap together on the left and right sides.
"""

import math
import os

import FreeCAD
import Part

V = FreeCAD.Vector

# ---------------------------------------------------------------- parameters
W = 105.0          # width along the rail
H = 110.0          # height
D = 60.0           # depth at the crown of the front face
WALL = 2.0         # wall thickness
BACK = 2.5         # back wall thickness
ZS = 14.0          # base / cover split plane
ZD = 30.0          # terminal shelf level (outer face of the doors)
HY = 33.0          # the raised CPU section ("hump") spans |y| < HY
R_FRONT = 180.0    # radius of the curved front face (axis along X)
R_DOOR = 60.0      # radius of the door faces
R_CORNER = 4.0     # vertical outer corners
R_FRONT_EDGE = 2.5 # edge round around the front face
R_SHELF_EDGE = 1.5

# I/O board (bottom of the stack)
BOARD = 100.0
IO_Z = 6.5         # underside of the I/O board
IO_T = 1.6

# Field terminals: pluggable 5.08 mm, screws to the front, wires out of the top/bottom face
PITCH = 5.08
TERM_FIRST_X = -43.18                   # pin 1 of both rows
TOP_ROW_N = 18                          # power, DI1-8 + 1M, AI1/AI2
BOT_ROW_N = 15                          # DO1-8 + 2L+ 2M, RS-485, AO + M
TERM_PIN_Y = 44.5                       # |y| of the pin line
TERM_TOP_Z = 25.0                       # top of the mated plug (must clear ZD - 2)
DI_POS = range(3, 11)                   # top-row positions of DI1..DI8 (0-based)
DO_POS = range(0, 8)                    # bottom-row positions of DO1..DO8

# Door hinge
HINGE_R = 1.5      # round of the door's hinge edge
HINGE_PIN_R = 0.9
HINGE_INSET = 2.4  # hinge axis distance from the top/bottom face
HINGE_Z = ZD - 1.5

# Openings
SMA_X, SMA_Z, SMA_D = 40.0, 46.0, 6.6          # bulkhead SMA on the hump top face (pointing up)
SMA_FLAT = 5.8                                  # D-flat width for anti-rotation (0 = round)
RJ45_X, RJ45_Z0, RJ45_W, RJ45_H = 41.5, 36.0, 16.4, 13.8   # P4 Ethernet, hump bottom face
USB_C = True
USB_X, USB_Z, USB_W, USB_H = -10.0, 44.0, 9.6, 3.8         # module USB-C, hump bottom face
EXP_Y, EXP_LEN, EXP_H = 0.0, 26.0, 9.5           # expansion header window, right side
STATUS_LEDS = [(-44.0, 22.0), (-44.0, 16.0)]     # RUN, ERR (light pipes from the CPU board)
RUNSTOP = (-44.0, 6.0, 4.0, 9.0)                 # x, y, w, h of the RUN/STOP slide switch slot
IO_LED_D = 1.8
IO_LED_Y = 28.5                                  # |y| of the DI (top) and DQ (bottom) LED rows
LABEL = (-20.0, 46.0, -18.0, 18.0, 0.4)          # x0, x1, y0, y1, depth of the front label recess

# DIN rail EN 60715 35 x 7.5, centred on y = 0
RAIL_HALF = 17.5
FLANGE = 5.0

# Mock-up only (for the clearance checks and the pictures)
STACK_H = 11.5     # board-to-board distance of the 2x10 header + socket
CPU_H = 60.0       # CPU board height (y)

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else os.path.join(os.getcwd(), "case")
OUT = os.path.join(HERE, "build")


# ---------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl_x(r, x0, x1, y, z):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def cyl_y(r, y0, y1, x, z):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def cyl_z(r, z0, z1, x, y):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))


def fillet(shape, r, pred, what):
    edges = [e for e in shape.Edges if pred(e.BoundBox)]
    if not edges:
        return shape
    try:
        return shape.makeFillet(r, edges)
    except Exception as exc:  # keep going with a sharp edge rather than fail
        print(f"warning: fillet '{what}' failed ({exc}); left sharp")
        return shape


def z_edge(bb):
    return bb.XLength < 1e-6 and bb.YLength < 1e-6 and bb.ZLength > 1e-6


def fuse(*shapes):
    s = shapes[0]
    for t in shapes[1:]:
        s = s.fuse(t)
    return s.removeSplitter()


def cut(s, *tools):
    for t in tools:
        s = s.cut(t)
    return s.removeSplitter()


def mirror_x(s):
    return s.mirror(V(0, 0, 0), V(1, 0, 0))


def mirror_y(s):
    return s.mirror(V(0, 0, 0), V(0, 1, 0))


def front_cyl(r):
    return cyl_x(r, -W, W, 0, D - R_FRONT)


def rows():
    """(sign, n, channel x0, channel x1) for the top and bottom terminal rows."""
    out = []
    for sign, n in ((1, TOP_ROW_N), (-1, BOT_ROW_N)):
        x0 = TERM_FIRST_X - PITCH / 2 - 1.0 - 0.6
        x1 = TERM_FIRST_X + (n - 1) * PITCH + PITCH / 2 + 1.0 + 0.6
        out.append((sign, n, x0, x1))
    return out


def bay(x0, x1):
    """Door bay: the channel plus a 1.2 mm ledge each side for the door to rest on."""
    return x0 - 1.2, x1 + 1.2


def hinge_y(sign):
    return sign * (H / 2 - HINGE_INSET)


SNAP_Y = (25.0, -25.0)


# ---------------------------------------------------------------- cover
def make_cover():
    low = box(-W / 2, W / 2, -H / 2, H / 2, ZS, ZD)
    low = fillet(low, R_CORNER, z_edge, "cover corners")
    low = fillet(low, R_SHELF_EDGE, lambda bb: bb.ZMin > ZD - 1e-6, "shelf edge")

    hump = box(-W / 2, W / 2, -HY, HY, ZS, D + 1)
    hump = fillet(hump, R_CORNER, z_edge, "hump corners")
    hump = hump.common(front_cyl(R_FRONT))
    hump = fillet(hump, R_FRONT_EDGE, lambda bb: bb.ZMin > ZD + 1, "front edge")

    shell = fuse(low, hump)

    # hollow it
    low_in = box(-W / 2 + WALL, W / 2 - WALL, -H / 2 + WALL, H / 2 - WALL, ZS - 1, ZD - WALL)
    low_in = fillet(low_in, R_CORNER - WALL, z_edge, "cavity corners")
    hump_in = box(-W / 2 + WALL, W / 2 - WALL, -HY + WALL, HY - WALL, ZS - 1, D)
    hump_in = hump_in.common(front_cyl(R_FRONT - WALL))
    shell = cut(shell, low_in, hump_in)

    adds, cuts = [], []
    for sign, _n, cx0, cx1 in rows():
        bx0, bx1 = bay(cx0, cx1)
        hy = hinge_y(sign)
        # hinge bosses under the shelf, carrying the pin holes
        for xa, xb in ((bx0 - 2.0, bx0), (bx1, bx1 + 2.0)):
            adds.append(box(xa, xb, sign * (H / 2 - WALL), sign * (H / 2 - 5.0), ZD - 4.0, ZD - 1.0))
        # terminal channel: open to the front (door) and out of the top/bottom face (wires)
        cuts.append(box(cx0, cx1, sign * HY, sign * (H / 2 + 1), ZS - 1, ZD + 1))
        # door bay, deeper at the hinge so the rounded door edge can turn
        cuts.append(box(bx0, bx1, sign * HY, sign * (H / 2 + 1), ZD - 2.0, ZD + 2))
        cuts.append(box(bx0, bx1, hy - sign * (HINGE_R + 0.4), sign * (H / 2 + 1),
                        HINGE_Z - HINGE_R - 0.4, ZD + 2))
        # pin holes
        cuts.append(cyl_x(HINGE_PIN_R + 0.15, bx0 - 1.6, bx0 + 0.1, hy, HINGE_Z))
        cuts.append(cyl_x(HINGE_PIN_R + 0.15, bx1 - 0.1, bx1 + 1.6, hy, HINGE_Z))
        # finger notch in the hump wall at the middle of the door
        xm = (bx0 + bx1) / 2
        cuts.append(box(xm - 7, xm + 7, sign * (HY - 1.2), sign * (HY + 0.1), ZD - 0.1, ZD + 3.5))

    # snap tongues on the inside of the left and right walls, reaching into the base
    for y in SNAP_Y:
        t = fuse(
            box(W / 2 - WALL - 1.3, W / 2 - WALL + 0.5, y - 5, y + 5, ZS, ZS + 3),
            box(W / 2 - WALL - 1.3, W / 2 - WALL - 0.1, y - 5, y + 5, ZS - 4.5, ZS),
            box(W / 2 - WALL - 0.1, W / 2 - WALL + 0.6, y - 5, y + 5, ZS - 4.2, ZS - 3.0),
        )
        adds += [t, mirror_x(t)]

    shell = fuse(shell, *adds)

    # SMA bulkhead, top face of the hump, with an anti-rotation flat
    sma = cyl_y(SMA_D / 2, HY - WALL - 1, HY + 1, SMA_X, SMA_Z)
    if SMA_FLAT:
        sma = sma.cut(box(SMA_X - SMA_D, SMA_X + SMA_D, HY - WALL - 2, HY + 2,
                          SMA_Z + SMA_FLAT - SMA_D / 2, SMA_Z + SMA_D))
    cuts.append(sma)
    # RJ45 and USB-C, bottom face of the hump
    cuts.append(box(RJ45_X - RJ45_W / 2, RJ45_X + RJ45_W / 2, -HY - 1, -HY + WALL + 1,
                    RJ45_Z0, RJ45_Z0 + RJ45_H))
    if USB_C:
        usb = box(USB_X - USB_W / 2 + USB_H / 2, USB_X + USB_W / 2 - USB_H / 2,
                  -HY - 1, -HY + WALL + 1, USB_Z - USB_H / 2, USB_Z + USB_H / 2)
        for x in (USB_X - USB_W / 2 + USB_H / 2, USB_X + USB_W / 2 - USB_H / 2):
            usb = usb.fuse(cyl_y(USB_H / 2, -HY - 1, -HY + WALL + 1, x, USB_Z))
        cuts.append(usb)

    # vent slots in the top and bottom faces of the hump
    keep_out = [(SMA_X, 1, 6), (RJ45_X, -1, RJ45_W / 2 + 3)]
    if USB_C:
        keep_out.append((USB_X, -1, USB_W / 2 + 3))
    for sign in (1, -1):
        x = -W / 2 + 12
        while x < W / 2 - 12:
            if not any(s == sign and abs(x - kx) < kw for kx, s, kw in keep_out):
                cuts.append(box(x - 0.8, x + 0.8, sign * (HY - WALL - 1), sign * (HY + 1), ZD + 4, ZD + 16))
            x += 4.0

    # front face: status LEDs, RUN/STOP, I/O LED rows, label recess
    for x, y in STATUS_LEDS:
        cuts.append(cyl_z(1.1, D - 8, D + 2, x, y))
    rx, ry, rw, rh = RUNSTOP
    cuts.append(box(rx - rw / 2, rx + rw / 2, ry - rh / 2, ry + rh / 2, D - 8, D + 2))
    for i in DI_POS:
        cuts.append(cyl_z(IO_LED_D / 2, D - 8, D + 2, TERM_FIRST_X + i * PITCH, IO_LED_Y))
    for i in DO_POS:
        cuts.append(cyl_z(IO_LED_D / 2, D - 8, D + 2, TERM_FIRST_X + i * PITCH, -IO_LED_Y))
    lx0, lx1, ly0, ly1, ld = LABEL
    label = front_cyl(R_FRONT + 5).cut(front_cyl(R_FRONT - ld)).common(box(lx0, lx1, ly0, ly1, D - 10, D + 6))
    cuts.append(label)

    # expansion connector window, right side (lower part is in the base)
    cuts.append(box(W / 2 - WALL - 1, W / 2 + 1, EXP_Y - EXP_LEN / 2, EXP_Y + EXP_LEN / 2,
                    ZS - 1, IO_Z + IO_T + EXP_H))

    return cut(shell, *cuts)


# ---------------------------------------------------------------- doors
def make_door(sign, cx0, cx1):
    bx0, bx1 = bay(cx0, cx1)
    x0, x1 = bx0 + 0.25, bx1 - 0.25
    hy = hinge_y(sign)
    y_in = sign * (HY + 0.3)
    yc = (y_in + hy) / 2
    slab = box(x0, x1, y_in, hy, ZD - 2.0, ZD + 2)
    crown = cyl_x(R_DOOR, x0 - 1, x1 + 1, yc, ZD + 0.8 - R_DOOR)
    door = slab.common(crown)
    door = fuse(door, cyl_x(HINGE_R, x0, x1, hy, HINGE_Z))
    # flat underside: nothing below ZD - 2 except the hinge barrel
    door = cut(door, box(x0 - 1, x1 + 1, y_in, hy - sign * HINGE_R, ZD - 5, ZD - 2.0))
    # recess on the inside for a wiring label
    door = cut(door, box(x0 + 6, x1 - 6, sign * (HY + 3), sign * (H / 2 - 5), ZD - 2.1, ZD - 1.6))
    pins = [cyl_x(HINGE_PIN_R, x0 - 1.4, x0 + 0.1, hy, HINGE_Z),
            cyl_x(HINGE_PIN_R, x1 - 0.1, x1 + 1.4, hy, HINGE_Z)]
    return fuse(door, *pins)


def open_door(door, sign, deg):
    """Rotate a door about its hinge axis; positive deg opens it."""
    d = door.copy()
    d.rotate(V(0, hinge_y(sign), HINGE_Z), V(1, 0, 0), -sign * deg)
    return d


# ---------------------------------------------------------------- base
LATCH_W = 13.6
GUIDE_X = (LATCH_W / 2 + 0.1, LATCH_W / 2 + 2.7)
LATCH_Z = (-2.3, -0.1)
POST = (1.0, 4.0, -33.5, -31.1)


def make_base():
    b = box(-W / 2, W / 2, -H / 2, H / 2, 0, ZS)
    b = fillet(b, R_CORNER, z_edge, "base corners")
    b = fillet(b, 1.0, lambda bb: bb.ZMax < 1e-6, "back edge")
    inner = box(-W / 2 + WALL, W / 2 - WALL, -H / 2 + WALL, H / 2 - WALL, BACK, ZS + 1)
    inner = fillet(inner, R_CORNER - WALL, z_edge, "base cavity corners")
    b = cut(b, inner)

    adds, cuts = [], []
    # I/O board standoffs (self-tapping M3 / M2.5 from the front) and holes
    for x in (-46.0, 46.0):
        for y in (-28.0, 28.0):
            adds.append(cyl_z(3.25, BACK - 0.5, IO_Z, x, y))
            cuts.append(cyl_z(1.25, BACK + 0.6, IO_Z + 1, x, y))
    # ribs under the terminal rows, either side of the pin line, against screwdriver force
    for sign, _n, cx0, cx1 in rows():
        for dy in (-3.2, 3.2):
            y = sign * TERM_PIN_Y + dy
            adds.append(box(cx0 + 1, cx1 - 1, y - 0.8, y + 0.8, BACK - 0.5, IO_Z))
        # wire slot in the top / bottom wall above the board
        cuts.append(box(cx0, cx1, sign * (H / 2 - WALL - 1), sign * (H / 2 + 1), IO_Z + IO_T + 1.5, ZS + 1))
    # snap windows for the cover tongues
    for y in SNAP_Y:
        w = box(W / 2 - WALL - 0.5, W / 2 + 0.5, y - 5.3, y + 5.3, ZS - 4.4, ZS - 2.8)
        cuts += [w, mirror_x(w)]
    # expansion connector window, right side
    cuts.append(box(W / 2 - WALL - 1, W / 2 + 1, EXP_Y - EXP_LEN / 2, EXP_Y + EXP_LEN / 2,
                    IO_Z + IO_T, ZS + 1))

    # DIN rail: three fixed hooks over the top flange
    for x in (-35.0, 0.0, 35.0):
        adds.append(box(x - 5, x + 5, RAIL_HALF + 0.1, RAIL_HALF + 3.0, -2.4, 0.2))
        adds.append(box(x - 5, x + 5, RAIL_HALF - 2.0, RAIL_HALF + 3.0, -2.4, -1.15))
    # latch guides (L-section) and the spring post
    for s in (1, -1):
        g0, g1 = GUIDE_X
        adds.append(box(s * g0, s * g1, -H / 2, -RAIL_HALF - 4.5, -2.6, 0.2))
        adds.append(box(s * (LATCH_W / 2 - 1.3), s * g1, -H / 2, -RAIL_HALF - 4.5, -2.6, -2.35))
    px0, px1, py0, py1 = POST
    adds.append(box(px0, px1, py0, py1, -2.0, 0.2))
    return cut(fuse(b, *adds), *cuts)


def make_latch():
    """Sliding DIN latch. Pull down with a screwdriver in the slot to release."""
    z0, z1 = LATCH_Z
    hw = LATCH_W / 2
    body = box(-hw, hw, -H / 2 - 6.5, -RAIL_HALF - 0.2, z0, z1)
    lip = box(-hw, hw, -RAIL_HALF - 0.2, -RAIL_HALF + 2.0, z0, -1.15)
    tab = box(-hw, hw, -H / 2 - 6.5, -H / 2 - 1.0, z0 - 1.5, z1)
    latch = fuse(body, lip, tab)
    # screwdriver slot
    latch = cut(latch, box(-3.5, 3.5, -H / 2 - 4.5, -H / 2 - 3.0, z0 - 2, z1 + 1))
    # spring: window with a cantilever arm that bears on the post of the base
    latch = cut(latch, box(-5.0, 5.0, -46.0, -28.0, z0 - 1, z1 + 1))
    latch = fuse(latch, box(-5.1, 3.8, -31.0, -29.8, z0, z1))
    return latch


# ---------------------------------------------------------------- mock-up
def make_mocks():
    m = {}
    m["io_board"] = box(-BOARD / 2, BOARD / 2, -BOARD / 2, BOARD / 2, IO_Z, IO_Z + IO_T)
    terms = []
    for sign, n, cx0, cx1 in rows():
        terms.append(box(cx0 + 0.6, cx1 - 0.6, sign * (TERM_PIN_Y - 6.0), sign * (BOARD / 2 + 0.5),
                         IO_Z + IO_T, TERM_TOP_Z))
    m["terminals"] = fuse(*terms)
    cpu_z = IO_Z + IO_T + STACK_H
    m["cpu_board"] = box(-49.0, 49.0, -CPU_H / 2, CPU_H / 2, cpu_z, cpu_z + 1.6)
    m["stack_header"] = box(-12.7, 12.7, -2.54, 2.54, IO_Z + IO_T, cpu_z)
    m["rj45"] = box(RJ45_X - 8.0, RJ45_X + 8.0, -HY + WALL + 0.2, -HY + WALL + 21.5,
                    RJ45_Z0 + 0.2, RJ45_Z0 + 13.6)
    sma = fuse(cyl_y(SMA_D / 2 - 0.2, HY - 12, HY + 9.5, SMA_X, SMA_Z),
               cyl_z(3.0, SMA_Z, SMA_Z + 16, SMA_X, HY + 6.5))  # right-angle plug
    if SMA_FLAT:
        sma = cut(sma, box(SMA_X - SMA_D, SMA_X + SMA_D, HY - 13, HY + 0.5,
                           SMA_Z + SMA_FLAT - SMA_D / 2, SMA_Z + SMA_D))
    m["sma"] = sma
    return m


# ---------------------------------------------------------------- checks and export
def check(parts, mocks, doors):
    report = []

    def overlap(name_a, a, name_b, b, tol=0.05):
        v = a.common(b).Volume
        ok = v <= tol
        report.append(f"{'ok  ' if ok else 'FAIL'} {name_a} x {name_b}: {v:.3f} mm3")
        return ok

    all_ok = True
    for n, s in parts.items():
        valid = s.isValid() and len(s.Solids) >= 1
        report.append(f"{'ok  ' if valid else 'FAIL'} {n}: valid, {len(s.Solids)} solid(s), {s.Volume / 1000:.1f} cm3")
        all_ok &= valid
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            all_ok &= overlap(a, parts[a], b, parts[b])
    for mn, m in mocks.items():
        for pn, p in parts.items():
            all_ok &= overlap(mn, m, pn, p)
    for sign, door in doors:
        for deg in (30, 60, 90, 105):
            d = open_door(door, sign, deg)
            all_ok &= overlap(f"door{'+' if sign > 0 else '-'} open {deg}deg", d, "cover", parts["cover"])
        # the SMA right-angle plug must not stop the top door
        if sign > 0:
            all_ok &= overlap("top door open 105deg", open_door(door, sign, 105), "sma plug", mocks["sma"])
    report.append("terminal top %.1f mm, door underside %.1f mm" % (TERM_TOP_Z, ZD - 2.0))
    all_ok &= TERM_TOP_Z < ZD - 2.0 - 0.5
    return all_ok, report


def build(export=True):
    cover = make_cover()
    base = make_base()
    latch = make_latch()
    doors = []
    parts = {"base": base, "cover": cover, "latch": latch}
    for sign, _n, cx0, cx1 in rows():
        d = make_door(sign, cx0, cx1)
        parts["door_top" if sign > 0 else "door_bottom"] = d
        doors.append((sign, d))
    mocks = make_mocks()
    ok, report = check(parts, mocks, doors)
    print("\n".join(report))
    print("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")

    if export:
        os.makedirs(OUT, exist_ok=True)
        doc = FreeCAD.newDocument("plc_case")
        for n, s in list(parts.items()) + [("mock_" + k, v) for k, v in mocks.items()]:
            o = doc.addObject("Part::Feature", n)
            o.Shape = s
            if not n.startswith("mock_"):
                s.exportStep(os.path.join(OUT, n + ".step"))
                s.exportStl(os.path.join(OUT, n + ".stl"))
        Part.makeCompound(list(parts.values())).exportStep(os.path.join(OUT, "assembly.step"))
        doc.recompute()
        doc.saveAs(os.path.join(OUT, "plc_case.FCStd"))
        if FreeCAD.GuiUp:
            import FreeCADGui
            colours = {"base": (0.20, 0.22, 0.24), "cover": (0.20, 0.22, 0.24), "latch": (0.12, 0.12, 0.12),
                       "door_top": (0.55, 0.58, 0.60), "door_bottom": (0.55, 0.58, 0.60)}
            for o in doc.Objects:
                vo = o.ViewObject
                if o.Name in colours:
                    vo.ShapeColor = colours[o.Name]
                else:
                    vo.Transparency = 60
            FreeCADGui.SendMsgToActiveView("ViewFit")
    return parts, mocks, ok


if __name__ in ("__main__", "plc_case") or FreeCAD.GuiUp or os.environ.get("PLC_CASE_BUILD"):
    build()
