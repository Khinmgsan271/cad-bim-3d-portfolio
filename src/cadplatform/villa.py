"""Lantern Court House drawing set.

Generates a true-scale DXF model and A3 plot sheets (DXF, PDF, SVG)
from the shared study geometry. Independent portfolio study by Khin Mg San.
Not for construction.
"""

from __future__ import annotations

from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment

from cadplatform.dxfutil import Pen, audit, draw_titleblock, export_plots, new_doc
from cadplatform.massing import write_massing
from cadplatform.study_house import (
    AX,
    AY,
    COL,
    COURT_ROOM,
    D,
    EXT_T,
    FFL_FF,
    FFL_GF,
    GRID_X,
    GRID_Y,
    PARAPET_TOP,
    ROOF_TOS,
    STAIR_N_TREADS,
    STAIR_RISER,
    STAIR_TREAD,
    STAIR_X0,
    STAIR_Y0,
    STAIR_Y1,
    VOID_ROOM,
    W,
    furniture,
    openings,
    drawing_index,
    quantity_summary,
    rooms,
    solid_pieces,
    stair_treads,
    validate_model,
    walls,
)

PLAN_ORIGIN = (46.0, 102.0)
PLAN_SCALE = 100


def _wall_map():
    return {w.id: w for w in walls()}


def _openings(storey: str):
    return [o for o in openings() if o.storey == storey]


def draw_grids(pen: Pen, extra: float = 2200) -> None:
    for x, name in zip(AX, GRID_X):
        pen.line(x, -extra, x, D + extra, "A-GRID", 9)
        pen.circle(x, -extra, 450, "A-GRID", 18)
        pen.circle(x, D + extra, 450, "A-GRID", 18)
        pen.text(name, x, -extra, 400, "A-GRID", bold=True)
        pen.text(name, x, D + extra, 400, "A-GRID", bold=True)
    for y, name in zip(AY, GRID_Y):
        pen.line(-extra, y, W + extra, y, "A-GRID", 9)
        pen.circle(-extra, y, 450, "A-GRID", 18)
        pen.circle(W + extra, y, 450, "A-GRID", 18)
        pen.text(name, -extra, y, 400, "A-GRID", bold=True)
        pen.text(name, W + extra, y, 400, "A-GRID", bold=True)


def draw_columns(pen: Pen) -> None:
    for x in AX:
        for y in AY:
            pen.solid(x - COL / 2, y - COL / 2, x + COL / 2, y + COL / 2, "A-COLS")
            pen.rect(x - COL / 2, y - COL / 2, x + COL / 2, y + COL / 2, "A-COLS", 35)


def _minor_arc(a0: float, a1: float) -> tuple[float, float]:
    a0 %= 360
    a1 %= 360
    delta = (a1 - a0) % 360
    if delta <= 180:
        return a0, a0 + delta
    return a1, a1 + ((a0 - a1) % 360)


def draw_opening_symbol(pen: Pen, opening, wall) -> None:
    kind = opening.kind
    if wall.horizontal:
        y_glass = (wall.y0 + wall.y1) / 2
        if kind == "window":
            for frac in (0.35, 0.5, 0.65):
                y = wall.y0 + (wall.y1 - wall.y0) * frac
                pen.line(opening.x0, y, opening.x1, y, "A-GLAZ", 18)
            pen.line(opening.x0, wall.y0, opening.x0, wall.y1, "A-GLAZ", 25)
            pen.line(opening.x1, wall.y0, opening.x1, wall.y1, "A-GLAZ", 25)
            return
        if kind == "slider":
            pen.line(opening.x0, wall.y0 + 30, opening.x1, wall.y0 + 30, "A-DOOR", 25)
            pen.line(opening.x0, wall.y1 - 30, opening.x1, wall.y1 - 30, "A-DOOR", 25)
            mid = (opening.x0 + opening.x1) / 2
            pen.line(mid, wall.y0, mid, wall.y1, "A-DOOR", 18)
            return
        # hinged door
        inward = 1 if opening.swing != "out" else -1
        if wall.face == "N":
            inward *= -1
        if wall.face == "I" and opening.swing == "in":
            inward = 1
        hy = wall.y1 if inward > 0 else wall.y0
        hx = opening.x0 if opening.hinge == "start" else opening.x1
        width = opening.width
        pen.line(hx, hy, hx, hy + inward * width, "A-DOOR", 25)
        closed = 0 if opening.hinge == "start" else 180
        opened = 90 if inward > 0 else 270
        if opening.hinge == "end":
            opened = 90 if inward > 0 else 270
        a0, a1 = _minor_arc(closed, opened)
        pen.arc(hx, hy, width, a0, a1, "A-DOOR", 18)
        return

    if kind == "window":
        for frac in (0.35, 0.5, 0.65):
            x = wall.x0 + (wall.x1 - wall.x0) * frac
            pen.line(x, opening.y0, x, opening.y1, "A-GLAZ", 18)
        pen.line(wall.x0, opening.y0, wall.x1, opening.y0, "A-GLAZ", 25)
        pen.line(wall.x0, opening.y1, wall.x1, opening.y1, "A-GLAZ", 25)
        return
    if kind == "slider":
        pen.line(wall.x0 + 30, opening.y0, wall.x0 + 30, opening.y1, "A-DOOR", 25)
        pen.line(wall.x1 - 30, opening.y0, wall.x1 - 30, opening.y1, "A-DOOR", 25)
        mid = (opening.y0 + opening.y1) / 2
        pen.line(wall.x0, mid, wall.x1, mid, "A-DOOR", 18)
        return
    inward = 1 if wall.face != "E" else -1
    if opening.swing == "out":
        inward *= -1
    hx = wall.x1 if inward > 0 else wall.x0
    hy = opening.y0 if opening.hinge == "start" else opening.y1
    width = opening.width
    pen.line(hx, hy, hx + inward * width, hy, "A-DOOR", 25)
    closed = 90 if opening.hinge == "start" else 270
    opened = 0 if inward > 0 else 180
    a0, a1 = _minor_arc(closed, opened)
    pen.arc(hx, hy, width, a0, a1, "A-DOOR", 18)


def _tag_xy(opening, wall) -> tuple[float, float]:
    """Place the tag in the room, clear of the wall poche."""
    mx = (opening.x0 + opening.x1) / 2
    my = (opening.y0 + opening.y1) / 2
    gap = 480
    if wall.face == "S":
        return mx, wall.y1 + gap
    if wall.face == "N":
        return mx, wall.y0 - gap
    if wall.face == "W":
        return wall.x1 + gap, my
    if wall.face == "E":
        return wall.x0 - gap, my
    if wall.horizontal:
        return mx, wall.y1 + gap
    return wall.x1 + gap, my


def _room_label(room) -> tuple[str, float, float]:
    """Short name and a point that stays inside the room."""
    names = {
        ("GF", "Covered court"): "COVERED",
        ("GF", "Courtyard"): "COURT",
        ("GF", "Guest bedroom"): "GUEST BED",
        ("GF", "Stair hall"): "HALL",
        ("FF", "Master bedroom"): "MASTER",
        ("FF", "Bedroom 2"): "BED 2",
        ("FF", "Bedroom 3"): "BED 3",
        ("FF", "Open to below"): "VOID",
    }
    label = names.get((room.storey, room.name), room.name.upper())
    cx = (room.x0 + room.x1) / 2
    cy = (room.y0 + room.y1) / 2
    if room.name == "Stair hall":
        cy = 8900
    elif room.name == "Family":
        cy = 11900
    elif room.name == "Gallery":
        cy = 6400
    elif room.name == "Dressing":
        cy = 6200
    elif room.name == "Ensuite":
        cy = 6800
    elif room.name == "Covered court":
        cy = 7000
    elif room.name == "Courtyard":
        cy = 6400
    elif room.name == "Laundry":
        cy = 5600
    elif room.name == "WC":
        cy = 7200
    return label, cx, cy


def draw_plan(pen: Pen, storey: str, heading: str) -> None:
    draw_grids(pen)
    storey_walls = [w for w in walls() if w.storey == storey and w.kind in {"external", "internal", "partition"}]
    holes = _openings(storey)
    wmap = _wall_map()
    for wall in storey_walls:
        for x0, y0, x1, y1 in solid_pieces(wall, holes):
            pen.solid(x0, y0, x1, y1)
            pen.rect(x0, y0, x1, y1, "A-WALL", 50 if wall.kind == "external" else 35)
        for opening in holes:
            if opening.wall_id == wall.id:
                draw_opening_symbol(pen, opening, wall)
                tx, ty = _tag_xy(opening, wall)
                pen.text(opening.tag, tx, ty, 180, "A-ANNO")
    draw_columns(pen)

    if storey == "GF":
        # Balcony / porch roof overhead.
        pen.rect(5600, -1600, 9800, 0, "A-HIDN", 13)
        pen.text("PORCH BELOW BALCONY", 7700, -800, 280, "A-HIDN")
        _draw_stair(pen, up=True)
    if storey == "FF":
        pen.rect(5600, -1600, 9800, 0, "A-FLOR", 25)
        pen.text("BALCONY", 7700, -800, 300, "A-ANNO", bold=True)
        vx0, vy0, vx1, vy1 = VOID_ROOM
        pen.line(vx0, vy0, vx1, vy1, "A-HIDN", 18)
        pen.line(vx0, vy1, vx1, vy0, "A-HIDN", 18)
        pen.text("OPEN TO BELOW", (vx0 + vx1) / 2, (vy0 + vy1) / 2, 220, "A-ANNO", bold=True)
        cx0, cy0, cx1, cy1 = COURT_ROOM
        pen.line(cx0, cy0, cx1, cy1, "A-HIDN", 18)
        pen.line(cx0, cy1, cx1, cy0, "A-HIDN", 18)
        pen.text("OPEN TO SKY", (cx0 + cx1) / 2, (cy0 + cy1) / 2 - 600, 220, "A-ANNO", bold=True)
        _draw_rails(pen)
        _draw_stair(pen, up=False)

    for room in rooms():
        if room.storey != storey:
            continue
        if room.name in {"Open to below", "Courtyard void"}:
            continue
        if room.name == "Balcony":
            continue
        label, cx, cy = _room_label(room)
        narrow = (room.x1 - room.x0) < 3200 or (room.y1 - room.y0) < 2800
        name_h = 200 if narrow else 260
        pen.text(label, cx, cy + 160, name_h, "A-ANNO", bold=True)
        pen.text(f"{room.area:.1f} m²", cx, cy - 180, 180, "A-ANNO")

    for item in furniture():
        if item["storey"] != storey:
            continue
        pen.rect(item["x0"], item["y0"], item["x1"], item["y1"], "A-FURN", 13)

    # Overall and grid dimension chains. Offsets are in model millimetres.
    pen.dim_h(0, AX[1], 0, -2800)
    pen.dim_h(AX[1], AX[2], 0, -2800)
    pen.dim_h(AX[2], W, 0, -2800)
    pen.dim_h(0, W, 0, -4200)
    pen.dim_v(0, AY[1], 0, -2800)
    pen.dim_v(AY[1], AY[2], 0, -2800)
    pen.dim_v(AY[2], D, 0, -2800)
    pen.dim_v(0, D, 0, -4200)

    # A few opening widths on the south wall, clear of the overall chain.
    for opening in holes:
        wall = wmap[opening.wall_id]
        if wall.face == "S" and opening.kind in {"door", "slider", "window"}:
            pen.dim_h(opening.x0, opening.x1, 200, -1400)

    pen.text(heading, W / 2, D + 1500, 500, "A-ANNO", bold=True)
    pen.text("1:100", W / 2, D + 900, 280, "A-ANNO")
    _north(pen, W + 1400, D - 400)
    # Section marks.
    _section_mark(pen, -900, 2500, "A", "left")
    _section_mark(pen, W + 900, 2500, "A", "right")
    _section_mark(pen, -900, 10900, "B", "left")
    _section_mark(pen, W + 900, 10900, "B", "right")


def _draw_rails(pen: Pen) -> None:
    for wall in walls():
        if wall.storey == "FF" and wall.kind == "railing":
            pen.rect(wall.x0, wall.y0, wall.x1, wall.y1, "A-RAIL", 25)


def _draw_stair(pen: Pen, up: bool) -> None:
    x = STAIR_X0
    for i in range(STAIR_N_TREADS):
        x1 = x + STAIR_TREAD
        pen.line(x1, STAIR_Y0, x1, STAIR_Y1, "A-STRS", 18)
        x = x1
    pen.line(STAIR_X0, STAIR_Y0, STAIR_X0 + STAIR_N_TREADS * STAIR_TREAD, STAIR_Y0, "A-STRS", 35)
    pen.line(STAIR_X0, STAIR_Y1, STAIR_X0 + STAIR_N_TREADS * STAIR_TREAD, STAIR_Y1, "A-STRS", 35)
    ymid = (STAIR_Y0 + STAIR_Y1) / 2
    x_end = STAIR_X0 + STAIR_N_TREADS * STAIR_TREAD
    if up:
        pen.line(STAIR_X0 + 200, ymid, x_end - 200, ymid, "A-STRS", 35)
        pen.line(x_end - 500, ymid - 180, x_end - 200, ymid, "A-STRS", 35)
        pen.line(x_end - 500, ymid + 180, x_end - 200, ymid, "A-STRS", 35)
        pen.text("UP 20 R", (STAIR_X0 + x_end) / 2, ymid + 350, 280, "A-STRS", bold=True)
    else:
        pen.line(x_end - 200, ymid, STAIR_X0 + 200, ymid, "A-STRS", 35)
        pen.text("DN 20 R", (STAIR_X0 + x_end) / 2, ymid + 350, 280, "A-STRS", bold=True)
    pen.text(f"R {STAIR_RISER:.0f}  T {STAIR_TREAD:.0f}", (STAIR_X0 + x_end) / 2, STAIR_Y0 - 400, 240, "A-STRS")


def _north(pen: Pen, x, y) -> None:
    pen.circle(x, y, 700, "A-SYMB", 25)
    pen.line(x, y - 500, x, y + 500, "A-SYMB", 35)
    pen.line(x, y + 500, x - 180, y + 220, "A-SYMB", 35)
    pen.line(x, y + 500, x + 180, y + 220, "A-SYMB", 35)
    pen.text("N", x, y + 1050, 360, "A-SYMB", bold=True)


def _section_mark(pen: Pen, x, y, letter: str, side: str) -> None:
    pen.circle(x, y, 500, "A-SECT", 35)
    pen.line(x - 500, y, x + 500, y, "A-SECT", 35)
    pen.text(letter, x, y + 180, 280, "A-SECT", bold=True)
    direction = 900 if side == "left" else -900
    pen.line(x, y, x + direction, y, "A-SECT", 35)


def draw_roof(pen: Pen) -> None:
    draw_grids(pen, extra=1800)
    pen.rect(0, 0, W, D, "A-ROOF", 50)
    pen.rect(150, 150, W - 150, D - 150, "A-ROOF", 25)
    cx0, cy0, cx1, cy1 = COURT_ROOM
    pen.rect(cx0, cy0, cx1, cy1, "A-ROOF", 50)
    pen.line(cx0, cy0, cx1, cy1, "A-HIDN", 18)
    pen.line(cx0, cy1, cx1, cy0, "A-HIDN", 18)
    pen.text("COURTYARD VOID", (cx0 + cx1) / 2, (cy0 + cy1) / 2, 320, "A-ANNO", bold=True)
    # Falls in screed. The structural slab is modeled level.
    pen.line(2000, 2000, 2000, 11000, "A-ROOF", 18)
    pen.line(2000, 11000, 1800, 10400, "A-ROOF", 18)
    pen.line(2000, 11000, 2200, 10400, "A-ROOF", 18)
    pen.text("1:100 FALL", 2000, 6000, 280, "A-ROOF", rotation=90)
    pen.line(13000, 2000, 13000, 11000, "A-ROOF", 18)
    pen.line(13000, 11000, 12800, 10400, "A-ROOF", 18)
    pen.line(13000, 11000, 13200, 10400, "A-ROOF", 18)
    pen.text("1:100 FALL", 13000, 6000, 280, "A-ROOF", rotation=90)
    pen.circle(2000, 11500, 250, "A-SYMB", 25)
    pen.circle(13000, 11500, 250, "A-SYMB", 25)
    pen.text("RD1", 2000, 12000, 280, "A-ANNO")
    pen.text("RD2", 13000, 12000, 280, "A-ANNO")
    pen.text("PARAPET 900 HIGH", W / 2, -900, 280, "A-ANNO")
    pen.text("ROOF PLAN", W / 2, D + 1500, 500, "A-ANNO", bold=True)
    pen.text("Slab drawn level. Falls are in screed, 1:100.", W / 2, D + 900, 250, "A-ANNO")
    pen.dim_h(0, W, 0, -2800)
    pen.dim_v(0, D, 0, -2800)
    _north(pen, W + 1400, D - 400)


def _elev_opening(pen: Pen, x0, x1, z0, z1, kind: str) -> None:
    pen.rect(x0, z0, x1, z1, "A-DOOR" if kind != "window" else "A-GLAZ", 35)
    inset = 70
    pen.rect(x0 + inset, z0 + inset, x1 - inset, z1 - inset, "A-GLAZ", 18)
    if kind == "window" and (x1 - x0) > 900:
        mid = (x0 + x1) / 2
        pen.line(mid, z0, mid, z1, "A-GLAZ", 13)
    if kind != "window":
        pen.line(x0, z0, x1, z1, "A-DOOR", 13)


def draw_elevation(pen: Pen, face: str, heading: str) -> None:
    horizontal = face in {"S", "N"}
    length = W if horizontal else D
    pen.line(0, 0, length, 0, "A-WALL", 50)
    pen.line(0, 0, 0, PARAPET_TOP, "A-WALL", 50)
    pen.line(length, 0, length, PARAPET_TOP, "A-WALL", 50)
    pen.line(0, PARAPET_TOP, length, PARAPET_TOP, "A-WALL", 50)
    pen.line(0, ROOF_TOS, length, ROOF_TOS, "A-WALL", 25)
    for z, label in (
        (FFL_GF, "±0.000"),
        (FFL_FF, "+3.600"),
        (ROOF_TOS, "+7.200"),
        (PARAPET_TOP, "+8.100"),
    ):
        pen.line(-400, z, length, z, "A-HIDN" if z not in (0,) else "A-WALL", 13)
        pen.text(label, -700, z, 250, "A-ANNO", align="mr")
    if face == "S":
        pen.rect(5600, FFL_FF - 150, 9800, FFL_FF, "A-WALL", 35)
        pen.line(5600, FFL_FF, 5600, FFL_FF + 1100, "A-RAIL", 25)
        pen.line(9800, FFL_FF, 9800, FFL_FF + 1100, "A-RAIL", 25)
        pen.line(5600, FFL_FF + 1100, 9800, FFL_FF + 1100, "A-RAIL", 25)
        pen.text("BALCONY", 7700, FFL_FF + 500, 250, "A-ANNO")
    for opening in openings():
        wall = _wall_map()[opening.wall_id]
        if wall.face != face or wall.kind == "railing":
            continue
        if horizontal:
            a0, a1 = opening.x0, opening.x1
        else:
            a0, a1 = opening.y0, opening.y1
        _elev_opening(pen, a0, a1, opening.sill_z, opening.head, opening.kind)
        pen.text(opening.tag, (a0 + a1) / 2, opening.sill_z - 280, 200, "A-ANNO")
    pen.dim_h(0, length, 0, -1800)
    pen.dim_v(0, FFL_FF, length, 1200)
    pen.dim_v(FFL_FF, ROOF_TOS, length, 1200)
    pen.dim_v(ROOF_TOS, PARAPET_TOP, length, 1200)
    pen.text(heading, length / 2, PARAPET_TOP + 1200, 450, "A-ANNO", bold=True)
    pen.text("1:100", length / 2, PARAPET_TOP + 700, 250, "A-ANNO")


def _cut_rect(pen: Pen, x0, x1, z0, z1) -> None:
    pen.hatch_ansi(x0, z0, x1, z1, scale=8)
    pen.rect(x0, z0, x1, z1, "A-SECT", 50)


def draw_section_at_y(pen: Pen, ycut: float, name: str, heading: str) -> None:
    """Longitudinal section, X horizontal, Z vertical, looking north."""
    pen.line(-1500, 0, W + 1500, 0, "A-WALL", 50)
    pen.text("GROUND", W / 2, -500, 250, "A-ANNO")
    # Slabs and walls the cut plane passes through.
    from cadplatform.study_house import COURT, VOID, slabs

    for slab in slabs():
        if slab.id == "S-BAL":
            continue
        xs = [p[0] for p in slab.outer]
        ys = [p[1] for p in slab.outer]
        if not (min(ys) - 1 <= ycut <= max(ys) + 1):
            continue
        holes = []
        for hole in slab.holes:
            hy = [p[1] for p in hole]
            hx = [p[0] for p in hole]
            if min(hy) <= ycut <= max(hy):
                holes.append((min(hx), max(hx)))
        spans = [(min(xs), max(xs))]
        for a, b in holes:
            nxt = []
            for s0, s1 in spans:
                if b <= s0 or a >= s1:
                    nxt.append((s0, s1))
                else:
                    if a > s0:
                        nxt.append((s0, a))
                    if b < s1:
                        nxt.append((b, s1))
            spans = nxt
        for s0, s1 in spans:
            _cut_rect(pen, s0, s1, slab.z0, slab.z1)

    for wall in walls():
        if wall.kind in {"railing", "parapet", "upstand"}:
            continue
        if wall.y0 < ycut < wall.y1 and wall.thickness < wall.length and not wall.horizontal:
            _cut_rect(pen, wall.x0, wall.x1, wall.z0, wall.z1)
        elif wall.horizontal and wall.y0 < ycut < wall.y1:
            _cut_rect(pen, wall.x0, wall.x1, wall.z0, wall.z1)

    from cadplatform.study_house import BEAM_W, beams

    for beam in beams():
        if beam.y0 < ycut < beam.y1 and (beam.x1 - beam.x0) < (beam.y1 - beam.y0):
            _cut_rect(pen, beam.x0, beam.x1, beam.z0, beam.z1)
        elif beam.y0 < ycut < beam.y1 and abs((beam.y0 + beam.y1) / 2 - ycut) <= BEAM_W:
            _cut_rect(pen, beam.x0, beam.x1, beam.z0, beam.z1)

    # Stair profile when the cut passes through the flight.
    if STAIR_Y0 < ycut < STAIR_Y1:
        prev_x = STAIR_X0
        prev_z = 0.0
        for _x0, x1, _zb, zt in stair_treads():
            pen.line(prev_x, prev_z, prev_x, zt, "A-STRS", 35)
            pen.line(prev_x, zt, x1, zt, "A-STRS", 35)
            _cut_rect(pen, _x0, x1, _zb, zt)
            prev_x, prev_z = x1, zt
        pen.line(prev_x, prev_z, prev_x, FFL_FF, "A-STRS", 35)
        pen.text("STAIR 20R × 180", STAIR_X0 + 2000, 1800, 250, "A-STRS")

    # Far north wall, beyond the cut, drawn light.
    pen.rect(0, 0, W, PARAPET_TOP, "A-HIDN", 13)
    for z, label in ((0, "±0.000"), (FFL_FF, "+3.600"), (ROOF_TOS, "+7.200")):
        pen.text(label, W + 400, z, 250, "A-ANNO", align="ml")
    if VOID[1] < ycut < VOID[3]:
        pen.text("DOUBLE HEIGHT", (VOID[0] + VOID[2]) / 2, 4500, 280, "A-ANNO", bold=True)
    if COURT[1] < ycut < COURT[3]:
        pen.text("COURTYARD", (COURT[0] + COURT[2]) / 2, 4500, 280, "A-ANNO", bold=True)
    pen.text(heading, W / 2, PARAPET_TOP + 1400, 450, "A-ANNO", bold=True)
    pen.text(f"SECTION {name}  ·  LOOKING NORTH  ·  1:100", W / 2, PARAPET_TOP + 800, 250, "A-ANNO")
    pen.dim_v(0, FFL_FF, -800, -800)
    pen.dim_v(FFL_FF, ROOF_TOS, -800, -800)


def _paper_table(msp, x, y, headers, rows, widths, row_h=5.4) -> float:
    total_w = sum(widths)
    all_rows = [headers] + rows
    for i, row in enumerate(all_rows):
        yy = y - i * row_h
        msp.add_lwpolyline(
            [(x, yy - row_h), (x + total_w, yy - row_h), (x + total_w, yy), (x, yy)],
            close=True,
            dxfattribs={"layer": "A-TTLB", "lineweight": 13},
        )
        cx = x
        for text, width in zip(row, widths):
            ent = msp.add_text(
                str(text),
                dxfattribs={
                    "layer": "A-ANNO",
                    "style": "BODB" if i == 0 else "BODY",
                    "height": 2.0 if i == 0 else 1.9,
                },
            )
            ent.set_placement((cx + 1.2, yy - row_h * 0.68), align=TextEntityAlignment.MIDDLE_LEFT)
            cx += width
    return y - len(all_rows) * row_h


def _notes_column(msp) -> None:
    notes = [
        "NOTES",
        "1. Dimensions in millimetres.",
        "2. Levels in metres to FFL.",
        "3. Figured dims govern.",
        "4. Areas to wall faces.",
        "   Columns not deducted.",
        "5. EW1 external wall 200 RC.",
        "6. IW1 internal wall 100 block.",
        "7. Dashed lines are overhead",
        "   or beyond.",
        "8. Structural sizes are",
        "   coordination allowances,",
        "   not a calculation.",
        "9. No surveyed site.",
        "10. Study only. Not for",
        "    construction.",
    ]
    y = 270
    for i, line in enumerate(notes):
        ent = msp.add_text(
            line,
            dxfattribs={
                "layer": "A-ANNO",
                "style": "BODB" if i == 0 else "BODY",
                "height": 2.6 if i == 0 else 2.1,
            },
        )
        ent.set_placement((318, y), align=TextEntityAlignment.MIDDLE_LEFT)
        y -= 8.2


def _sheet(number: str, title: str, scale_label: str, dimlfac: float):
    doc = new_doc(dimlfac=dimlfac, ltscale=12)
    msp = doc.modelspace()
    draw_titleblock(msp, number, title, scale_label)
    return doc, msp


def sheet_cover():
    doc, msp = _sheet("A-000", "Cover and drawing index", "—", 1)
    q = quantity_summary()
    msp.add_text(
        "LANTERN COURT HOUSE",
        dxfattribs={"layer": "A-ANNO", "style": "BODB", "height": 8},
    ).set_placement((28, 250), align=TextEntityAlignment.LEFT)
    lines = [
        "Two-storey courtyard house  ·  independent design study",
        "Khin Mg San  ·  civil engineering student, Bangkok",
        "Hot-humid climate assumptions. No real site and no client.",
        f"Footprint {q['footprint_m2']:.0f} m²   ·   Enclosed GFA {q['gfa_enclosed_m2']:.0f} m²",
        f"Courtyard {q['courtyard_m2']:.1f} m²   ·   Balcony {q['balcony_m2']:.1f} m²",
        f"Doors {q['doors']}   ·   Windows {q['windows']}",
        "Status P01  ·  2026-12-09  ·  not for construction",
    ]
    y = 232
    for line in lines:
        msp.add_text(line, dxfattribs={"layer": "A-ANNO", "style": "BODY", "height": 3.2}).set_placement(
            (28, y), align=TextEntityAlignment.LEFT
        )
        y -= 8
    rows = [[row["number"], row["title"], row["scale"], "P01"] for row in drawing_index()]
    _paper_table(
        msp,
        28,
        160,
        ["SHEET", "TITLE", "SCALE", "REV"],
        rows,
        [28, 150, 40, 20],
        row_h=7,
    )
    return doc


def sheet_notes():
    doc, msp = _sheet("A-001", "General notes, symbols and abbreviations", "—", 1)
    blocks = [
        (20, 270, "GENERAL", [
            "Independent portfolio study by Khin Mg San.",
            "Civil engineering student, Bangkok.",
            "There is no client, employer or site survey.",
            "Drawings are not for construction or permit.",
            "Do not scale the drawings. Use figured dimensions.",
            "Units are millimetres unless a level is noted.",
            "Levels are metres relative to ground-floor FFL.",
            "Room areas are measured to wall faces.",
            "Column areas are not deducted from room areas.",
            "External walls EW1: 200 mm reinforced concrete.",
            "Internal walls IW1: 100 mm concrete block.",
            "Storey height 3600 mm floor to floor.",
            "Clear height to beam soffit is 3000 mm.",
            "Roof slab is level. Falls of 1:100 are in screed.",
            "Courtyard is open to the sky.",
            "South living bay is double-height.",
            "A gallery bridge links the first floor around the court.",
        ]),
        (210, 270, "ABBREVIATIONS", [
            "FFL  finished floor level",
            "TOS  top of structure",
            "RC   reinforced concrete",
            "EW   external wall",
            "IW   internal wall",
            "RD   roof drain",
            "GFA  gross floor area, enclosed",
            "P01  portfolio issue",
            "LC-27 study identification",
        ]),
        (210, 175, "STRUCTURAL NOTE", [
            "Columns 300×300, beams 250×400,",
            "slabs 150 and pad footings 1200×1200×400",
            "are drawn so the BIM model can be",
            "coordinated. They are not the result",
            "of a structural calculation and they",
            "are not a specification.",
        ]),
    ]
    for x, y, title, lines in blocks:
        msp.add_text(title, dxfattribs={"layer": "A-ANNO", "style": "BODB", "height": 3.4}).set_placement(
            (x, y), align=TextEntityAlignment.LEFT
        )
        yy = y - 8
        for line in lines:
            msp.add_text(line, dxfattribs={"layer": "A-ANNO", "style": "BODY", "height": 2.4}).set_placement(
                (x, yy), align=TextEntityAlignment.LEFT
            )
            yy -= 6.2
    # Symbol samples
    msp.add_text("SYMBOLS", dxfattribs={"layer": "A-ANNO", "style": "BODB", "height": 3.4}).set_placement(
        (20, 130), align=TextEntityAlignment.LEFT
    )
    samples = [
        (30, 110, "Grid bubble — column centre"),
        (30, 96, "Section mark — letter and direction"),
        (30, 82, "Solid poche — wall or column cut"),
        (30, 68, "Dashed line — overhead or beyond"),
    ]
    for x, y, text in samples:
        msp.add_circle((x, y), 4, dxfattribs={"layer": "A-SYMB"})
        msp.add_text(text, dxfattribs={"layer": "A-ANNO", "style": "BODY", "height": 2.5}).set_placement(
            (x + 10, y), align=TextEntityAlignment.MIDDLE_LEFT
        )
    return doc


def sheet_site():
    doc, msp = _sheet("A-100", "Conceptual site plan", "1:200", 200)
    pen = Pen(msp, (70, 78), 200)
    # Assumed plot 28 m × 24 m. Building placed with stated setbacks.
    plot_w, plot_d = 28000, 24000
    ox, oy = 6000, 5000  # building origin inside the plot
    pen.rect(0, 0, plot_w, plot_d, "A-SITE", 50)
    pen.rect(ox, oy, ox + W, oy + D, "A-WALL", 50)
    pen.solid(ox, oy, ox + W, oy + D)
    pen.text("LANTERN COURT HOUSE", ox + W / 2, oy + D / 2, 700, "A-ANNO", bold=True)
    pen.text("CONCEPTUAL PLOT — NO SURVEY", plot_w / 2, plot_d + 1200, 600, "A-ANNO", bold=True)
    pen.dim_h(0, ox, 0, -1500)
    pen.dim_h(ox, ox + W, 0, -1500)
    pen.dim_h(ox + W, plot_w, 0, -1500)
    pen.dim_v(0, oy, 0, -1500)
    pen.dim_v(oy, oy + D, 0, -1500)
    pen.dim_v(oy + D, plot_d, 0, -1500)
    pen.text("ASSUMED SOUTH SETBACK", ox + W / 2, oy / 2, 450, "A-ANNO")
    pen.text("N", plot_w - 1500, plot_d - 1500, 700, "A-SYMB", bold=True)
    # Driveway sketch on the east, graphic only.
    pen.rect(ox + W, oy, ox + W + 3500, oy + 6000, "A-FLOR", 25)
    pen.text("YARD", ox + W + 1750, oy + 3000, 400, "A-ANNO")
    msp.add_text(
        "Setbacks are compositional assumptions, not planning compliance.",
        dxfattribs={"layer": "A-ANNO", "style": "BODY", "height": 2.4},
    ).set_placement((300, 58), align=TextEntityAlignment.LEFT)
    return doc


def sheet_plan(number, title, storey, heading):
    doc, msp = _sheet(number, title, "1:100", PLAN_SCALE)
    pen = Pen(msp, PLAN_ORIGIN, PLAN_SCALE)
    draw_plan(pen, storey, heading)
    _notes_column(msp)
    return doc


def sheet_roof():
    doc, msp = _sheet("A-103", "Roof plan", "1:100", PLAN_SCALE)
    pen = Pen(msp, PLAN_ORIGIN, PLAN_SCALE)
    draw_roof(pen)
    _notes_column(msp)
    return doc


def sheet_elevations(number, title, faces):
    doc, msp = _sheet(number, title, "1:100", 100)
    x = 28
    for face, heading in faces:
        pen = Pen(msp, (x, 78), 100)
        length = W if face in {"S", "N"} else D
        draw_elevation(pen, face, heading)
        x += length / 100 + 28
    return doc


def sheet_sections():
    doc, msp = _sheet("A-301", "Sections A-A and B-B", "1:100", 100)
    pen_a = Pen(msp, (24, 78), 100)
    draw_section_at_y(pen_a, 2500, "A-A", "SECTION A-A")
    pen_b = Pen(msp, (230, 78), 100)
    draw_section_at_y(pen_b, 10900, "B-B", "SECTION B-B")
    return doc


def sheet_schedules():
    doc, msp = _sheet("A-401", "Door, window and finish schedules", "—", 1)
    doors = [o for o in openings() if o.kind in {"door", "slider"}]
    wins = [o for o in openings() if o.kind == "window"]

    def row(o):
        loc = o.wall_id
        return [o.tag, o.name[:22], o.kind, f"{o.width:.0f}", f"{o.height:.0f}", f"{o.sill:.0f}", o.storey]

    headers = ["TAG", "NAME", "TYPE", "W", "H", "SILL", "FL"]
    widths = [16, 48, 18, 16, 16, 16, 12]
    msp.add_text("DOORS", dxfattribs={"layer": "A-ANNO", "style": "BODB", "height": 3.2}).set_placement(
        (16, 272), align=TextEntityAlignment.LEFT
    )
    _paper_table(msp, 16, 266, headers, [row(o) for o in doors], widths, row_h=5.15)
    msp.add_text("WINDOWS", dxfattribs={"layer": "A-ANNO", "style": "BODB", "height": 3.2}).set_placement(
        (214, 272), align=TextEntityAlignment.LEFT
    )
    _paper_table(msp, 214, 266, headers, [row(o) for o in wins], widths, row_h=5.15)
    msp.add_text(
        "Nominal clear sizes in millimetres. Sill is from that floor's FFL. Areas are to wall faces.",
        dxfattribs={"layer": "A-ANNO", "style": "BODY", "height": 2.0},
    ).set_placement((16, 132), align=TextEntityAlignment.LEFT)
    finish_rows = [[r.storey, r.name, f"{r.area:.1f}", r.finish] for r in rooms()]
    mid = (len(finish_rows) + 1) // 2
    msp.add_text("ROOM FINISHES", dxfattribs={"layer": "A-ANNO", "style": "BODB", "height": 2.8}).set_placement(
        (16, 122), align=TextEntityAlignment.LEFT
    )
    _paper_table(msp, 16, 116, ["FL", "ROOM", "m²", "FLOOR"], finish_rows[:mid], [12, 36, 14, 48], row_h=4.3)
    _paper_table(msp, 214, 116, ["FL", "ROOM", "m²", "FLOOR"], finish_rows[mid:], [12, 36, 14, 48], row_h=4.3)
    return doc


def sheet_details():
    doc, msp = _sheet("A-501", "Wall section and details", "1:20 / 1:10", 20)
    # Detail 1 — window in external wall, 1:20. Local x = thickness, local y = height.
    pen = Pen(msp, (30, 100), 20)
    # Wall
    pen.hatch_ansi(0, 0, 200, 2800, scale=4)
    pen.rect(0, 0, 200, 2800, "A-DETL", 50)
    # Plaster lines
    pen.line(-15, 0, -15, 2800, "A-DETL", 13)
    pen.line(215, 0, 215, 2800, "A-DETL", 13)
    # Slab edge
    pen.hatch_ansi(-400, -200, 800, -50, scale=4)
    pen.rect(-400, -200, 800, -50, "A-DETL", 35)
    pen.text("150 SLAB", 900, -120, 180, "A-ANNO", align="ml")
    # Window opening sill 900 head 2100
    pen.rect(-20, 900, 220, 2100, "A-GLAZ", 25)
    pen.line(40, 900, 40, 2100, "A-GLAZ", 18)
    pen.line(160, 900, 160, 2100, "A-GLAZ", 18)
    pen.text("GLAZING", 400, 1500, 180, "A-ANNO", align="ml")
    pen.dim_v(0, 900, 200, 500)
    pen.dim_v(900, 2100, 200, 500)
    pen.dim_v(2100, 2800, 200, 500)
    pen.dim_h(0, 200, 0, -700)
    pen.text("EW1 200 RC + 15 PLASTER", 100, 3100, 220, "A-ANNO", bold=True)
    pen.text("DETAIL 1  ·  1:20  ·  TYPICAL WINDOW", 100, 3400, 200, "A-ANNO")
    pen.text("STUDY DETAIL — NOT A SPECIFICATION", 100, -700, 180, "A-ANNO")

    # Detail 2 — parapet, 1:10. Only a short length of slab is drawn so it stays on the sheet.
    pen2 = Pen(msp, (248, 150), 10)
    pen2.hatch_ansi(0, -150, 700, 0, scale=2)
    pen2.rect(0, -150, 700, 0, "A-DETL", 35)
    pen2.hatch_ansi(0, 0, 150, 900, scale=2)
    pen2.rect(0, 0, 150, 900, "A-DETL", 50)
    pen2.line(-20, 25, 150, 25, "A-DETL", 18)
    pen2.text("WATERPROOFING AND SCREED", 220, 180, 120, "A-ANNO", align="ml")
    pen2.text("1:100 FALL IN SCREED", 220, 40, 120, "A-ANNO", align="ml")
    pen2.text("PARAPET 150 × 900", 220, 560, 140, "A-ANNO", bold=True)
    pen2.dim_v(0, 900, 150, 280)
    pen2.dim_h(0, 150, 0, -350)
    pen2.text("DETAIL 2  ·  1:10", 0, 1050, 140, "A-ANNO", bold=True)
    pen2.text("Slab is level in the model.", 0, -520, 120, "A-ANNO")
    return doc


def sheet_stair():
    """Six treads of the real stair, at 1:20. Riser and going match the model."""
    doc, msp = _sheet("A-502", "Stair detail", "1:20", 20)
    pen = Pen(msp, (50, 90), 20)
    x = 0.0
    z = 0.0
    for i in range(6):
        z_top = z + STAIR_RISER
        x1 = x + STAIR_TREAD
        pen.hatch_ansi(x, z_top - 150, x1, z_top, scale=3)
        pen.rect(x, z_top - 150, x1, z_top, "A-DETL", 50)
        pen.line(x, z, x, z_top, "A-DETL", 35)
        pen.line(x, z_top, x1, z_top, "A-DETL", 35)
        x, z = x1, z_top
    pen.dim_v(0, STAIR_RISER, 0, -500)
    pen.dim_h(0, STAIR_TREAD, STAIR_RISER, 400)
    pen.text("RISER 180", -200, STAIR_RISER / 2, 160, "A-ANNO", align="mr")
    pen.text("GOING 260", STAIR_TREAD / 2, STAIR_RISER + 700, 160, "A-ANNO")
    pen.text("SIX TREADS OF THE FLIGHT", 700, 1500, 180, "A-ANNO", bold=True)
    pen.text("20 risers × 180.  19 goings × 260.  Width 1100.", 0, -280, 140, "A-ANNO", align="ml")
    pen.text("Study detail. Not a specification.", 0, -520, 130, "A-ANNO", align="ml")
    # Plan of one tread.
    pen2 = Pen(msp, (250, 110), 20)
    pen2.rect(0, 0, STAIR_TREAD, 1100, "A-DETL", 50)
    pen2.dim_h(0, STAIR_TREAD, 0, -400)
    pen2.dim_v(0, 1100, STAIR_TREAD, 400)
    pen2.text("TREAD PLAN", 130, 1400, 180, "A-ANNO", bold=True)
    pen2.text("1100 mm between strings", 130, -700, 150, "A-ANNO")
    return doc


def sheet_jamb():
    """Door jamb and threshold at 1:5, using the 200 mm external wall."""
    doc, msp = _sheet("A-503", "Door jamb and threshold", "1:5", 5)
    # Section through the threshold. x = thickness, y = height.
    pen = Pen(msp, (36, 120), 5)
    pen.hatch_ansi(0, 0, 200, 400, scale=1.2)
    pen.rect(0, 0, 200, 400, "A-DETL", 50)
    pen.line(-15, 0, -15, 400, "A-DETL", 18)
    pen.line(215, 0, 215, 400, "A-DETL", 18)
    pen.hatch_ansi(-300, -150, 500, 0, scale=1.2)
    pen.rect(-300, -150, 500, 0, "A-DETL", 35)
    # Threshold and door leaf, 40 mm thick, opening inward (+x is inside).
    pen.rect(200, 0, 240, 20, "A-DOOR", 25)
    pen.rect(210, 20, 250, 380, "A-DOOR", 35)
    pen.dim_h(0, 200, 0, -280)
    pen.dim_v(0, 20, 250, 200)
    pen.text("JAMB — EW1 200 + 15 PLASTER", 0, 520, 70, "A-ANNO", bold=True)
    pen.text("THRESHOLD 20", 360, 40, 55, "A-ANNO", align="ml")
    pen.text("DOOR LEAF 40", 360, 200, 55, "A-ANNO", align="ml")
    pen.text("150 GROUND SLAB", 0, -220, 55, "A-ANNO")
    pen.text("Nominal sizes from the door schedule. Study detail, not a specification.", 0, -400, 48, "A-ANNO", align="ml")
    # Plan of the jamb.
    pen2 = Pen(msp, (230, 130), 5)
    pen2.hatch_ansi(0, 0, 200, 700, scale=1.2)
    pen2.rect(0, 0, 200, 700, "A-DETL", 50)
    pen2.line(40, 0, 40, 700, "A-GLAZ", 18)
    pen2.line(160, 0, 160, 700, "A-GLAZ", 18)
    pen2.dim_h(0, 200, 0, -250)
    pen2.text("PLAN AT JAMB", 100, 850, 70, "A-ANNO", bold=True)
    pen2.text("Frame drawn at 40 mm each side.", 100, -450, 48, "A-ANNO")
    return doc


def sheet_footing():
    """Pad footing at the size used in the study model. Not engineered."""
    doc, msp = _sheet("A-504", "Conceptual pad footing", "1:20", 20)
    pen = Pen(msp, (150, 150), 20)
    # Footing 1200 wide, top at -900, bottom at -1300. Column 300 from -900 up.
    pen.hatch_ansi(-600, -1300, 600, -900, scale=4)
    pen.rect(-600, -1300, 600, -900, "A-DETL", 50)
    pen.hatch_ansi(-150, -900, 150, 200, scale=4)
    pen.rect(-150, -900, 150, 200, "A-DETL", 50)
    pen.line(-1800, -900, 1800, -900, "A-HIDN", 13)
    pen.dim_h(-600, 600, -1300, -400)
    pen.dim_v(-1300, -900, 600, 400)
    pen.dim_h(-150, 150, 200, 300)
    pen.text("PAD 1200 × 1200 × 400", 0, -1900, 180, "A-ANNO", bold=True)
    pen.text("COLUMN 300 × 300", 0, 450, 160, "A-ANNO")
    pen.text("CONCEPTUAL — NOT ENGINEERED", 0, 800, 180, "A-ANNO", bold=True)
    pen.text("Top of footing −0.900 m.  No soil investigation.", 0, 1050, 150, "A-ANNO")
    pen.text("Same pad under every grid column.", 900, 200, 150, "A-ANNO", align="ml")
    return doc


def build_model_dxf(path: Path) -> None:
    """True-scale millimetre model. Open this file to measure the building 1:1."""
    doc = new_doc(dimlfac=1, ltscale=800)
    msp = doc.modelspace()
    msp.add_text(
        "LANTERN COURT HOUSE — TRUE SCALE MODEL (mm) — KHIN MG SAN — NOT FOR CONSTRUCTION",
        dxfattribs={"layer": "A-ANNO", "style": "BODB", "height": 600},
    ).set_placement((0, -8000), align=TextEntityAlignment.LEFT)
    placements = [
        (draw_plan, (0, 0), ("GF", "GROUND FLOOR PLAN")),
        (draw_plan, (0, 22000), ("FF", "FIRST FLOOR PLAN")),
        (draw_roof, (0, 44000), ()),
        (draw_elevation, (24000, 0), ("S", "SOUTH ELEVATION")),
        (draw_elevation, (24000, 14000), ("N", "NORTH ELEVATION")),
        (draw_elevation, (46000, 0), ("E", "EAST ELEVATION")),
        (draw_elevation, (46000, 14000), ("W", "WEST ELEVATION")),
        (draw_section_at_y, (24000, 30000), (2500, "A-A", "SECTION A-A")),
        (draw_section_at_y, (46000, 30000), (10900, "B-B", "SECTION B-B")),
    ]
    for fn, origin, args in placements:
        pen = Pen(msp, origin, 1)
        fn(pen, *args)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(path)


SHEETS = [
    ("A-000", sheet_cover),
    ("A-001", sheet_notes),
    ("A-100", sheet_site),
    ("A-101", lambda: sheet_plan("A-101", "Ground floor plan", "GF", "GROUND FLOOR PLAN")),
    ("A-102", lambda: sheet_plan("A-102", "First floor plan", "FF", "FIRST FLOOR PLAN")),
    ("A-103", sheet_roof),
    ("A-201", lambda: sheet_elevations("A-201", "Elevations — south and north", (("S", "SOUTH ELEVATION"), ("N", "NORTH ELEVATION")))),
    ("A-202", lambda: sheet_elevations("A-202", "Elevations — east and west", (("E", "EAST ELEVATION"), ("W", "WEST ELEVATION")))),
    ("A-301", sheet_sections),
    ("A-401", sheet_schedules),
    ("A-501", sheet_details),
    ("A-502", sheet_stair),
    ("A-503", sheet_jamb),
    ("A-504", sheet_footing),
]


def generate(outdir: Path, png: bool = False) -> dict:
    problems = validate_model()
    if problems:
        raise RuntimeError("Study model is inconsistent: " + "; ".join(problems))
    outdir = Path(outdir)
    sheets = outdir / "sheets"
    sheets.mkdir(parents=True, exist_ok=True)
    model_path = outdir / "LanternCourtHouse-model.dxf"
    build_model_dxf(model_path)
    model = ezdxf.readfile(model_path)
    errors = audit(model)
    if errors:
        raise RuntimeError(f"Model DXF audit failed: {errors[:5]}")
    report = {"model": str(model_path), "sheets": [], "summary": quantity_summary()}
    for number, factory in SHEETS:
        doc = factory()
        errors = audit(doc)
        if errors:
            raise RuntimeError(f"{number} audit failed: {errors[:5]}")
        stem = sheets / number
        doc.saveas(stem.with_suffix(".dxf"))
        export_plots(doc, stem, png=png)
        report["sheets"].append(number)
    import json

    summary_path = outdir / "summary.json"
    summary_path.write_text(json.dumps(report["summary"], indent=2), encoding="utf-8")
    massing = write_massing(outdir / "LanternCourtHouse-massing.glb")
    (outdir / "massing.json").write_text(json.dumps(massing, indent=2), encoding="utf-8")
    report["massing"] = massing
    return report


if __name__ == "__main__":
    import sys

    target = Path(sys.argv[1] if len(sys.argv) > 1 else "projects/01-luxury-villa/output")
    generate(target, png="--png" in sys.argv)
    print("wrote", target)
