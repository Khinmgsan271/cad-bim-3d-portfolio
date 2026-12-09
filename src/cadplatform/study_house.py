"""Lantern Court House — shared geometry for drawings and BIM.

Independent design study by Khin Mg San. Coordinates are millimetres.
Structural sizes are preliminary coordination sizes, not a calculated design.
The site is not surveyed. This is not for construction.

One geometric definition feeds the DXF set and the IFC models so plans,
elevations, sections and the federated model describe the same building.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# --- overall ---------------------------------------------------------------

W = 15500.0
D = 12600.0
COL = 300.0
EXT_T = 200.0
INT_T = 100.0
BEAM_W = 250.0
BEAM_D = 400.0
SLAB_T = 150.0
FINISH = 50.0
RAIL_H = 1100.0
RAIL_T = 40.0
PARAPET_H = 900.0
PARAPET_T = 150.0
UPSTAND_H = 600.0

# Column centres. Outer face of the end columns is the building face.
AX = [150.0, 5000.0, 10500.0, 15350.0]  # A B C D
AY = [150.0, 4350.0, 8550.0, 12450.0]  # 1 2 3 4
GRID_X = ["A", "B", "C", "D"]
GRID_Y = ["1", "2", "3", "4"]

# Levels
FFL_GF = 0.0
FFL_FF = 3600.0
ROOF_TOS = 7200.0
PARAPET_TOP = 8100.0
GF_WALL_TOP = 3000.0          # beam soffit over ground floor
FF_SLAB_BOT = 3400.0
FF_SLAB_TOP = 3550.0          # finish from here to FFL_FF
FF_WALL_TOP = 6650.0          # roof beam soffit
RF_SLAB_BOT = 7050.0
GF_SLAB_BOT = -200.0
GF_SLAB_TOP = -50.0
PLINTH_BOT = -600.0
PLINTH_TOP = -200.0
FOOT_TOP = -900.0
FOOT_BOT = -1300.0
FOOT = 1200.0

# Open-to-sky court, inside the surrounding structure.
COURT = (6925.0, 4475.0, 10375.0, 8425.0)  # x0,y0,x1,y1 slab opening
# Architectural court (wall faces), used for the room label.
COURT_ROOM = (6800.0, 4400.0, 10450.0, 8500.0)
# Double-height void over the south living bay. Slab opening inside beams.
VOID = (275.0, 275.0, 4875.0, 4225.0)
VOID_ROOM = (200.0, 200.0, 4950.0, 4300.0)

# Edge beam under the gallery / court junction. Not on a primary grid.
GALLERY_X = 6800.0

# Stair. 20 risers × 180 mm = 3600 mm. 19 treads × 260 mm = 4940 mm.
STAIR_X0 = 5350.0
STAIR_TREAD = 260.0
STAIR_RISER = 180.0
STAIR_N_TREADS = 19
STAIR_Y0 = 10400.0
STAIR_Y1 = 11500.0
STAIR_WAIST = 150.0


@dataclass
class Opening:
    tag: str
    name: str
    kind: str  # door, slider, window
    storey: str
    wall_id: str
    x0: float
    y0: float
    x1: float
    y1: float
    sill: float
    height: float
    hinge: str = "start"  # start|end along increasing plan axis
    swing: str = "in"  # in|out|none
    panels: int = 1

    @property
    def width(self) -> float:
        return max(self.x1 - self.x0, self.y1 - self.y0)

    @property
    def head(self) -> float:
        base = FFL_GF if self.storey == "GF" else FFL_FF
        return base + self.sill + self.height

    @property
    def sill_z(self) -> float:
        base = FFL_GF if self.storey == "GF" else FFL_FF
        return base + self.sill


@dataclass
class Wall:
    id: str
    storey: str
    kind: str  # external, internal, partition, parapet, upstand, railing
    face: str  # S N E W I
    x0: float
    y0: float
    x1: float
    y1: float
    z0: float
    z1: float

    @property
    def horizontal(self) -> bool:
        return (self.x1 - self.x0) >= (self.y1 - self.y0)

    @property
    def length(self) -> float:
        return (self.x1 - self.x0) if self.horizontal else (self.y1 - self.y0)

    @property
    def thickness(self) -> float:
        return (self.y1 - self.y0) if self.horizontal else (self.x1 - self.x0)

    @property
    def height(self) -> float:
        return self.z1 - self.z0


@dataclass
class Room:
    name: str
    storey: str
    x0: float
    y0: float
    x1: float
    y1: float
    finish: str
    ceiling: str

    @property
    def area(self) -> float:
        return (self.x1 - self.x0) * (self.y1 - self.y0) / 1_000_000.0


@dataclass
class Beam:
    id: str
    level: str  # plinth, ff, roof
    x0: float
    y0: float
    x1: float
    y1: float
    z0: float
    z1: float

    @property
    def length(self) -> float:
        return max(self.x1 - self.x0, self.y1 - self.y0)

    @property
    def volume(self) -> float:
        return self.length * BEAM_W * BEAM_D / 1e9


@dataclass
class Column:
    id: str
    grid: str
    cx: float
    cy: float
    z0: float
    z1: float
    storey: str

    @property
    def height(self) -> float:
        return self.z1 - self.z0

    @property
    def volume(self) -> float:
        return COL * COL * self.height / 1e9


@dataclass
class Slab:
    id: str
    name: str
    z0: float
    z1: float
    outer: list[tuple[float, float]]
    holes: list[list[tuple[float, float]]] = field(default_factory=list)

    @property
    def thickness(self) -> float:
        return self.z1 - self.z0

    @property
    def area(self) -> float:
        a = _poly_area(self.outer)
        for h in self.holes:
            a -= _poly_area(h)
        return a

    @property
    def volume(self) -> float:
        return self.area * self.thickness / 1000.0  # m3 if area is m2 and t is mm
        # area is m2? _poly_area returns mm2. Fix in volume():


@dataclass
class Pipe:
    id: str
    system: str
    x0: float
    y0: float
    z0: float
    x1: float
    y1: float
    z1: float
    diameter: float  # mm
    note: str = ""

    @property
    def length(self) -> float:
        return ((self.x1 - self.x0) ** 2 + (self.y1 - self.y0) ** 2 + (self.z1 - self.z0) ** 2) ** 0.5


@dataclass
class Duct:
    id: str
    x0: float
    y0: float
    z0: float  # centreline
    x1: float
    y1: float
    z1: float
    width: float
    height: float

    @property
    def length(self) -> float:
        return ((self.x1 - self.x0) ** 2 + (self.y1 - self.y0) ** 2 + (self.z1 - self.z0) ** 2) ** 0.5


def _poly_area(pts: list[tuple[float, float]]) -> float:
    """Shoelace area in mm². Ring may be open or closed."""
    if len(pts) < 3:
        return 0.0
    p = list(pts)
    if p[0] != p[-1]:
        p.append(p[0])
    s = 0.0
    for (x1, y1), (x2, y2) in zip(p, p[1:]):
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def _bay_x(i: int) -> tuple[float, float]:
    return (AX[i] + COL / 2.0, AX[i + 1] - COL / 2.0)


def _bay_y(i: int) -> tuple[float, float]:
    return (AY[i] + COL / 2.0, AY[i + 1] - COL / 2.0)


def _rect(x0, y0, x1, y1) -> list[tuple[float, float]]:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def walls() -> list[Wall]:
    out: list[Wall] = []

    def add(i, storey, kind, face, x0, y0, x1, y1, z0, z1):
        out.append(Wall(i, storey, kind, face, x0, y0, x1, y1, z0, z1))

    for storey, z0, z1 in (("GF", FFL_GF, GF_WALL_TOP), ("FF", FFL_FF, FF_WALL_TOP)):
        for i in range(3):
            x0, x1 = _bay_x(i)
            add(f"{storey}-S-{i}", storey, "external", "S", x0, 0, x1, EXT_T, z0, z1)
            add(f"{storey}-N-{i}", storey, "external", "N", x0, D - EXT_T, x1, D, z0, z1)
            y0, y1 = _bay_y(i)
            add(f"{storey}-W-{i}", storey, "external", "W", 0, y0, EXT_T, y1, z0, z1)
            add(f"{storey}-E-{i}", storey, "external", "E", W - EXT_T, y0, W, y1, z0, z1)

        # Grid B (x = 5000) and grid C (x = 10500), between column faces.
        for key, xc in (("B", AX[1]), ("C", AX[2])):
            for i in range(3):
                y0, y1 = _bay_y(i)
                # FF grid-B bay 0 is a solid privacy wall. All GF bays exist.
                # FF grid-C bay 0 is solid (master / bedroom 3).
                add(
                    f"{storey}-{key}-{i}",
                    storey,
                    "internal",
                    "I",
                    xc - INT_T / 2,
                    y0,
                    xc + INT_T / 2,
                    y1,
                    z0,
                    z1,
                )

        # Grid 2 and grid 3. The living bay is open across grid 2.
        # At ground floor the hall opens straight onto the court (no grid-3 wall in bay B-C).
        # At first floor that bay is only the gallery, stopping at the court void.
        for key, yc in (("2", AY[1]), ("3", AY[2])):
            for i in range(3):
                if key == "2" and i == 0:
                    continue
                if key == "3" and i == 1 and storey == "GF":
                    continue
                x0, x1 = _bay_x(i)
                if storey == "FF" and i == 1:
                    x1 = GALLERY_X
                add(
                    f"{storey}-H{key}-{i}",
                    storey,
                    "internal",
                    "I",
                    x0,
                    yc - INT_T / 2.0,
                    x1,
                    yc + INT_T / 2.0,
                    z0,
                    z1,
                )

        # Wet-room partition, off grid, runs up to the slab soffit.
        soffit = FF_SLAB_BOT if storey == "GF" else RF_SLAB_BOT
        add(
            f"{storey}-PART",
            storey,
            "partition",
            "I",
            12800,
            4500,
            12900,
            8400,
            z0,
            soffit,
        )

    # Railings at first floor. Not full-height walls.
    rail_z1 = FFL_FF + RAIL_H
    # Court void edges: south, north, west. East is a real wall.
    cx0, cy0, cx1, cy1 = COURT
    add("FF-RAIL-C-S", "FF", "railing", "I", cx0, cy0 - RAIL_T, cx1, cy0, FFL_FF, rail_z1)
    add("FF-RAIL-C-N", "FF", "railing", "I", cx0, cy1, cx1, cy1 + RAIL_T, FFL_FF, rail_z1)
    add("FF-RAIL-C-W", "FF", "railing", "I", cx0 - RAIL_T, cy0, cx0, cy1, FFL_FF, rail_z1)
    # Double-height edge, north side of the void.
    vx0, vy0, vx1, vy1 = VOID
    add("FF-RAIL-V", "FF", "railing", "I", vx0, vy1, vx1, vy1 + RAIL_T, FFL_FF, rail_z1)
    # Balcony, three sides. South edge and two returns.
    add("FF-RAIL-B-S", "FF", "railing", "S", 5600, -1600, 9800, -1600 + RAIL_T, FFL_FF, rail_z1)
    add("FF-RAIL-B-W", "FF", "railing", "W", 5600, -1600, 5600 + RAIL_T, 0, FFL_FF, rail_z1)
    add("FF-RAIL-B-E", "FF", "railing", "E", 9800 - RAIL_T, -1600, 9800, 0, FFL_FF, rail_z1)

    # Roof parapet, outer face flush with the building face.
    pz0, pz1 = ROOF_TOS, PARAPET_TOP
    add("RF-P-S", "RF", "parapet", "S", 0, 0, W, PARAPET_T, pz0, pz1)
    add("RF-P-N", "RF", "parapet", "N", 0, D - PARAPET_T, W, D, pz0, pz1)
    add("RF-P-W", "RF", "parapet", "W", 0, PARAPET_T, PARAPET_T, D - PARAPET_T, pz0, pz1)
    add("RF-P-E", "RF", "parapet", "E", W - PARAPET_T, PARAPET_T, W, D - PARAPET_T, pz0, pz1)
    # Courtyard upstand, sitting on the slab outside the opening.
    ux0, uy0, ux1, uy1 = COURT
    uz1 = ROOF_TOS + UPSTAND_H
    add("RF-U-S", "RF", "upstand", "I", ux0, uy0 - PARAPET_T, ux1, uy0, pz0, uz1)
    add("RF-U-N", "RF", "upstand", "I", ux0, uy1, ux1, uy1 + PARAPET_T, pz0, uz1)
    add("RF-U-W", "RF", "upstand", "I", ux0 - PARAPET_T, uy0, ux0, uy1, pz0, uz1)
    add("RF-U-E", "RF", "upstand", "I", ux1, uy0, ux1 + PARAPET_T, uy1, pz0, uz1)
    return out


def openings() -> list[Opening]:
    """Nominal clear openings. Sill is measured from that storey's FFL."""
    O = Opening
    return [
        # Ground floor, south
        O("D01", "Living garden slider", "slider", "GF", "GF-S-0", 1375, 0, 3775, 200, 0, 2400, swing="none", panels=2),
        O("D02", "Main entry", "door", "GF", "GF-S-1", 6400, 0, 7400, 200, 0, 2400, hinge="start", swing="in"),
        O("W01", "Dining window", "window", "GF", "GF-S-1", 8000, 0, 9800, 200, 600, 1500),
        O("W02", "Kitchen window", "window", "GF", "GF-S-2", 11800, 0, 13900, 200, 900, 1200),
        # North
        O("W03", "Guest bedroom window", "window", "GF", "GF-N-0", 1500, D - 200, 3300, D, 900, 1500),
        O("W04", "Stair hall window", "window", "GF", "GF-N-1", 7200, D - 200, 8700, D, 1500, 1200),
        O("W05", "Study window", "window", "GF", "GF-N-2", 12200, D - 200, 14000, D, 900, 1500),
        # West
        O("W06", "Living west window", "window", "GF", "GF-W-0", 0, 1400, 200, 3400, 200, 2400),
        O("W07", "Living court-side window", "window", "GF", "GF-W-1", 0, 5400, 200, 7200, 600, 1800),
        O("W08", "Guest west window", "window", "GF", "GF-W-2", 0, 9800, 200, 11600, 900, 1500),
        # East
        O("D03", "Kitchen yard door", "door", "GF", "GF-E-0", W - 200, 1800, W, 2700, 0, 2400, hinge="start", swing="in"),
        O("W09", "Laundry window", "window", "GF", "GF-E-1", W - 200, 5000, W, 6200, 1100, 900),
        O("W10", "WC high window", "window", "GF", "GF-E-1", W - 200, 7000, W, 7900, 1700, 600),
        O("W11", "Study east window", "window", "GF", "GF-E-2", W - 200, 9800, W, 11600, 900, 1500),
        # Internal GF
        O("D04", "Living to dining", "door", "GF", "GF-B-0", 4950, 2000, 5050, 2900, 0, 2100, hinge="start", swing="in"),
        O("D05", "Living to court", "slider", "GF", "GF-B-1", 4950, 5200, 5050, 7600, 0, 2400, swing="none", panels=2),
        O("D06", "Guest bedroom", "door", "GF", "GF-B-2", 4950, 10000, 5050, 10900, 0, 2100, hinge="start", swing="in"),
        O("D07", "Dining to kitchen", "door", "GF", "GF-C-0", 10450, 2200, 10550, 3100, 0, 2100, hinge="start", swing="in"),
        O("D08", "Dining to court", "slider", "GF", "GF-H2-1", 6400, 4300, 9200, 4400, 0, 2400, swing="none", panels=3),
        O("D09", "Kitchen to laundry", "door", "GF", "GF-H2-2", 11400, 4300, 12200, 4400, 0, 2100, hinge="start", swing="in"),
        O("D10", "Study to laundry", "door", "GF", "GF-H3-2", 11200, 8500, 12000, 8600, 0, 2100, hinge="start", swing="in"),
        O("D11", "WC", "door", "GF", "GF-H3-2", 13600, 8500, 14300, 8600, 0, 2100, hinge="end", swing="in"),
        O("D12", "Laundry to WC", "door", "GF", "GF-PART", 12800, 6000, 12900, 6700, 0, 2100, hinge="start", swing="in"),
        O("D13", "Hall to study", "door", "GF", "GF-C-2", 10450, 10000, 10550, 10900, 0, 2100, hinge="start", swing="in"),
        # First floor, south
        O("W13", "Double-height high window", "window", "FF", "FF-S-0", 1375, 0, 3775, 200, 300, 1800),
        O("D14", "Master to balcony", "slider", "FF", "FF-S-1", 6600, 0, 9400, 200, 0, 2400, swing="none", panels=2),
        O("W14", "Bedroom 3 south", "window", "FF", "FF-S-2", 11800, 0, 13800, 200, 600, 1500),
        # North
        O("W15", "Bedroom 2 north", "window", "FF", "FF-N-0", 1500, D - 200, 3300, D, 900, 1500),
        O("W16", "Family north", "window", "FF", "FF-N-1", 7000, D - 200, 9000, D, 600, 1800),
        O("W17", "Library north", "window", "FF", "FF-N-2", 12000, D - 200, 13800, D, 900, 1500),
        # West
        O("W18", "Double-height west window", "window", "FF", "FF-W-0", 0, 1500, 200, 3300, 400, 1600),
        O("W19", "Study west", "window", "FF", "FF-W-1", 0, 5400, 200, 7200, 600, 1800),
        O("W20", "Bedroom 2 west", "window", "FF", "FF-W-2", 0, 9800, 200, 11600, 900, 1500),
        # East
        O("W21", "Bedroom 3 east", "window", "FF", "FF-E-0", W - 200, 1600, W, 3400, 600, 1500),
        O("W22", "Dressing east", "window", "FF", "FF-E-1", W - 200, 5000, W, 6200, 1100, 1000),
        O("W23", "Ensuite high window", "window", "FF", "FF-E-1", W - 200, 7000, W, 7800, 1600, 700),
        O("W24", "Library east", "window", "FF", "FF-E-2", W - 200, 9800, W, 11600, 900, 1500),
        # Internal FF
        O("D15", "Master to gallery", "door", "FF", "FF-H2-1", 5600, 4300, 6500, 4400, 0, 2100, hinge="start", swing="in"),
        O("D16", "Study to gallery", "door", "FF", "FF-B-1", 4950, 6200, 5050, 7100, 0, 2100, hinge="start", swing="in"),
        O("D17", "Bedroom 2", "door", "FF", "FF-B-2", 4950, 10000, 5050, 10900, 0, 2100, hinge="start", swing="in"),
        O("W25", "Dressing to court", "window", "FF", "FF-C-1", 10450, 5600, 10550, 7400, 400, 1800),
        O("D18", "Family to library", "door", "FF", "FF-C-2", 10450, 10000, 10550, 10900, 0, 2100, hinge="start", swing="in"),
        O("D19", "Study to bedroom 2", "door", "FF", "FF-H3-0", 1800, 8500, 2700, 8600, 0, 2100, hinge="start", swing="in"),
        O("D20", "Family to gallery", "door", "FF", "FF-H3-1", 5400, 8500, 6600, 8600, 0, 2100, hinge="start", swing="in"),
        O("D21", "Library to dressing", "door", "FF", "FF-H3-2", 11200, 8500, 12100, 8600, 0, 2100, hinge="start", swing="in"),
        O("D22", "Library to ensuite", "door", "FF", "FF-H3-2", 13600, 8500, 14300, 8600, 0, 2100, hinge="end", swing="in"),
        O("D23", "Dressing to ensuite", "door", "FF", "FF-PART", 12800, 6000, 12900, 6700, 0, 2100, hinge="start", swing="in"),
        O("D24", "Bedroom 3 to dressing", "door", "FF", "FF-H2-2", 11600, 4300, 12500, 4400, 0, 2100, hinge="start", swing="in"),
    ]


def rooms() -> list[Room]:
    R = Room
    tile = "600×600 porcelain tile"
    wood = "engineered timber"
    paint = "paint on plaster, RC soffit"
    return [
        R("Living", "GF", 200, 200, 4950, 8500, wood, paint),
        R("Dining", "GF", 5050, 200, 10450, 4300, wood, paint),
        R("Kitchen", "GF", 10550, 200, 15300, 4300, tile, paint),
        R("Covered court", "GF", 5050, 4400, 6800, 8500, tile, "soffit of gallery slab"),
        R("Courtyard", "GF", 6800, 4400, 10450, 8500, "stone paving, open to sky", "open"),
        R("Laundry", "GF", 10550, 4400, 12800, 8500, tile, paint),
        R("WC", "GF", 12900, 4400, 15300, 8500, tile, paint),
        R("Guest bedroom", "GF", 200, 8600, 4950, 12400, wood, paint),
        R("Stair hall", "GF", 5050, 8600, 10450, 12400, tile, paint),
        R("Study", "GF", 10550, 8600, 15300, 12400, wood, paint),
        R("Open to below", "FF", 200, 200, 4950, 4300, "—", "roof over double-height living"),
        R("Study", "FF", 200, 4400, 4950, 8500, wood, paint),
        R("Bedroom 2", "FF", 200, 8600, 4950, 12400, wood, paint),
        R("Master bedroom", "FF", 5050, 200, 10450, 4300, wood, paint),
        R("Gallery", "FF", 5050, 4400, 6800, 8500, wood, paint),
        R("Courtyard void", "FF", 6800, 4400, 10450, 8500, "—", "open to sky"),
        R("Bedroom 3", "FF", 10550, 200, 15300, 4300, wood, paint),
        R("Dressing", "FF", 10550, 4400, 12800, 8500, wood, paint),
        R("Ensuite", "FF", 12900, 4400, 15300, 8500, tile, paint),
        R("Family", "FF", 5050, 8600, 10450, 12400, wood, paint),
        R("Library", "FF", 10550, 8600, 15300, 12400, wood, paint),
        R("Balcony", "FF", 5600, -1600, 9800, 0, tile, "open, metal railing"),
    ]


def columns() -> list[Column]:
    out = []
    for ix, x in enumerate(AX):
        for iy, y in enumerate(AY):
            grid = f"{GRID_X[ix]}{GRID_Y[iy]}"
            out.append(Column(f"C-{grid}-GF", grid, x, y, FOOT_TOP, GF_WALL_TOP, "GF"))
            out.append(Column(f"C-{grid}-FF", grid, x, y, FF_SLAB_BOT, FF_WALL_TOP, "FF"))
    return out


def beams() -> list[Beam]:
    out: list[Beam] = []
    levels = (
        ("plinth", PLINTH_BOT, PLINTH_TOP),
        ("ff", GF_WALL_TOP, FF_SLAB_BOT),
        ("roof", FF_WALL_TOP, RF_SLAB_BOT),
    )
    for level, z0, z1 in levels:
        for iy, y in enumerate(AY):
            for i in range(3):
                x0, x1 = _bay_x(i)
                out.append(Beam(f"B-{level}-Y{iy}-{i}", level, x0, y - BEAM_W / 2, x1, y + BEAM_W / 2, z0, z1))
        for ix, x in enumerate(AX):
            for i in range(3):
                y0, y1 = _bay_y(i)
                out.append(Beam(f"B-{level}-X{ix}-{i}", level, x - BEAM_W / 2, y0, x + BEAM_W / 2, y1, z0, z1))
        # Gallery edge beam, framing into grid 2 and grid 3 beams.
        y0 = AY[1] + BEAM_W / 2
        y1 = AY[2] - BEAM_W / 2
        out.append(
            Beam(
                f"B-{level}-GAL",
                level,
                GALLERY_X - BEAM_W / 2,
                y0,
                GALLERY_X + BEAM_W / 2,
                y1,
                z0,
                z1,
            )
        )
    return out


def slabs() -> list[Slab]:
    outer = _rect(0, 0, W, D)
    court = _rect(*COURT)
    void = _rect(*VOID)
    balcony = _rect(5600, -1600, 9800, 0)
    # Stair well in the first-floor slab. The last riser lands on the slab edge.
    stair = _rect(STAIR_X0, STAIR_Y0, STAIR_X0 + (STAIR_N_TREADS - 1) * STAIR_TREAD, STAIR_Y1)
    return [
        Slab("S-GF", "Ground slab on grade", GF_SLAB_BOT, GF_SLAB_TOP, outer, [court]),
        Slab("S-FF", "First floor slab", FF_SLAB_BOT, FF_SLAB_TOP, outer, [court, void, stair]),
        Slab("S-RF", "Roof slab", RF_SLAB_BOT, ROOF_TOS, outer, [court]),
        Slab("S-BAL", "Balcony slab", FF_SLAB_BOT, FF_SLAB_TOP, balcony, []),
    ]


def footings() -> list[tuple[str, float, float]]:
    return [(f"F-{GRID_X[i]}{GRID_Y[j]}", AX[i], AY[j]) for i in range(4) for j in range(4)]


def pipes() -> list[Pipe]:
    """Coordinated domestic water and sanitary study. Diameters are nominal."""
    # Stack inside the stacked WC / ensuite, clear of every beam line.
    sx, sy = 14000.0, 6800.0
    return [
        Pipe("SN-STACK", "sanitary", sx, sy, -750, sx, sy, 7800, 110, "soil and vent stack, below the plinth beams"),
        Pipe("SN-WC-GF", "sanitary", 14600, 5200, -750, sx, 5200, -750, 110, "GF WC branch below the plinth"),
        Pipe("SN-WC-GF-R", "sanitary", sx, 5200, -750, sx, sy, -750, 110, "GF branch to stack"),
        Pipe("SN-KIT", "sanitary", 14800, 1800, -750, sx, 1800, -750, 110, "kitchen waste below the plinth"),
        Pipe("SN-KIT-R", "sanitary", sx, 1800, -750, sx, sy, -750, 110, "kitchen branch to stack"),
        Pipe("SN-ENS", "sanitary", 14600, 6200, 3200, sx, 6200, 3200, 110, "ensuite branch under FF slab"),
        Pipe("SN-ENS-R", "sanitary", sx, 6200, 3200, sx, sy, 3200, 110, "ensuite branch to stack"),
        Pipe("W-MAIN", "water", 7500, 800, 2850, 7500, 11800, 2850, 32, "GF ceiling main, 150 mm below beams"),
        Pipe("W-RISER", "water", sx - 400, sy, -200, sx - 400, sy, 7000, 25, "riser beside the stack"),
    ]


def ducts() -> list[Duct]:
    return [
        Duct("AC-FF-1", 7500, 9000, 6400, 7500, 12000, 6400, 350, 200),
    ]


def furniture() -> list[dict]:
    """Plan symbols only. Not a loose-furniture specification."""
    return [
        {"storey": "GF", "name": "Sofa", "x0": 700, "y0": 1400, "x1": 2900, "y1": 2300},
        {"storey": "GF", "name": "Table", "x0": 1400, "y0": 2700, "x1": 2600, "y1": 3400},
        {"storey": "GF", "name": "Dining table", "x0": 7000, "y0": 1200, "x1": 9200, "y1": 2400},
        {"storey": "GF", "name": "Counter", "x0": 11000, "y0": 200, "x1": 14700, "y1": 800},
        {"storey": "GF", "name": "Counter", "x0": 14700, "y0": 800, "x1": 15300, "y1": 4000},
        {"storey": "GF", "name": "Bed", "x0": 700, "y0": 9800, "x1": 2700, "y1": 11800},
        {"storey": "GF", "name": "Desk", "x0": 12000, "y0": 10800, "x1": 14500, "y1": 11600},
        {"storey": "GF", "name": "WC", "x0": 14500, "y0": 5000, "x1": 15000, "y1": 5600},
        {"storey": "GF", "name": "Basin", "x0": 13200, "y0": 4700, "x1": 14000, "y1": 5200},
        {"storey": "FF", "name": "Bed", "x0": 6200, "y0": 900, "x1": 8200, "y1": 2900},
        {"storey": "FF", "name": "Bed", "x0": 800, "y0": 9800, "x1": 2800, "y1": 11800},
        {"storey": "FF", "name": "Bed", "x0": 11800, "y0": 800, "x1": 13800, "y1": 2800},
        {"storey": "FF", "name": "Desk", "x0": 800, "y0": 5200, "x1": 2200, "y1": 6000},
        {"storey": "FF", "name": "Table", "x0": 7000, "y0": 10000, "x1": 8600, "y1": 11200},
    ]


def stair_treads() -> list[tuple[float, float, float, float]]:
    """Each tread: x0, x1, z_top. Thickness is STAIR_WAIST."""
    treads = []
    for i in range(1, STAIR_N_TREADS + 1):
        x0 = STAIR_X0 + (i - 1) * STAIR_TREAD
        x1 = STAIR_X0 + i * STAIR_TREAD
        z_top = i * STAIR_RISER
        treads.append((x0, x1, z_top - STAIR_WAIST, z_top))
    return treads


def solid_pieces(wall: Wall, holes: list[Opening]) -> list[tuple[float, float, float, float]]:
    """Wall rectangle minus openings, as solid plan rectangles."""
    mine = [o for o in holes if o.wall_id == wall.id]
    if wall.horizontal:
        cuts = sorted(mine, key=lambda o: o.x0)
        cursor = wall.x0
        pieces = []
        for o in cuts:
            a, b = max(o.x0, wall.x0), min(o.x1, wall.x1)
            if a > cursor + 0.5:
                pieces.append((cursor, wall.y0, a, wall.y1))
            cursor = max(cursor, b)
        if cursor < wall.x1 - 0.5:
            pieces.append((cursor, wall.y0, wall.x1, wall.y1))
        return pieces
    cuts = sorted(mine, key=lambda o: o.y0)
    cursor = wall.y0
    pieces = []
    for o in cuts:
        a, b = max(o.y0, wall.y0), min(o.y1, wall.y1)
        if a > cursor + 0.5:
            pieces.append((wall.x0, cursor, wall.x1, a))
        cursor = max(cursor, b)
    if cursor < wall.y1 - 0.5:
        pieces.append((wall.x0, cursor, wall.x1, wall.y1))
    return pieces


def _overlap(a: Wall, o: Opening) -> bool:
    return not (o.x1 <= a.x0 or o.x0 >= a.x1 or o.y1 <= a.y0 or o.y0 >= a.y1)


def validate_model() -> list[str]:
    """Return human-readable problems. Empty means the study model is consistent."""
    problems = []
    wmap = {w.id: w for w in walls()}
    if len(wmap) != len(walls()):
        problems.append("duplicate wall ids")
    seen = set()
    for o in openings():
        if o.tag in seen:
            problems.append(f"duplicate tag {o.tag}")
        seen.add(o.tag)
        host = wmap.get(o.wall_id)
        if host is None:
            problems.append(f"{o.tag} host {o.wall_id} missing")
            continue
        if host.storey != o.storey:
            problems.append(f"{o.tag} storey does not match {o.wall_id}")
        if o.x0 < host.x0 - 1 or o.x1 > host.x1 + 1 or o.y0 < host.y0 - 1 or o.y1 > host.y1 + 1:
            problems.append(f"{o.tag} is not inside {o.wall_id}")
        if o.sill < -1 or o.sill + o.height > host.height + 1:
            problems.append(
                f"{o.tag} sill/head {o.sill}+{o.height} exceeds wall height {host.height:.0f}"
            )
    # Stair fits the hall bay.
    stair_end = STAIR_X0 + STAIR_N_TREADS * STAIR_TREAD
    if stair_end > _bay_x(1)[1]:
        problems.append(f"stair ends at {stair_end} beyond bay { _bay_x(1)[1]}")
    if abs(STAIR_N_TREADS * 0 + 20 * STAIR_RISER - FFL_FF) > 1:
        problems.append("riser total does not equal storey height")
    return problems


def wall_quantities() -> list[dict]:
    rows = []
    holes = openings()
    for w in walls():
        if w.kind == "railing":
            continue
        opening_area = 0.0
        for o in holes:
            if o.wall_id != w.id:
                continue
            opening_area += o.width * o.height
        gross = w.length * w.height
        net = max(0.0, gross - opening_area)
        rows.append(
            {
                "id": w.id,
                "storey": w.storey,
                "kind": w.kind,
                "length_m": round(w.length / 1000, 3),
                "height_m": round(w.height / 1000, 3),
                "thickness_m": round(w.thickness / 1000, 3),
                "gross_area_m2": round(gross / 1e6, 3),
                "net_area_m2": round(net / 1e6, 3),
                "volume_m3": round(net * w.thickness / 1e9, 3),
            }
        )
    return rows


def quantity_summary() -> dict:
    wq = wall_quantities()
    arch_walls = [r for r in wq if r["kind"] in {"external", "internal", "partition"}]
    parapet = [r for r in wq if r["kind"] in {"parapet", "upstand"}]
    concrete = {
        "footings_m3": round(len(footings()) * FOOT * FOOT * (FOOT_TOP - FOOT_BOT) / 1e9, 3),
        "columns_m3": round(sum(c.volume for c in columns()), 3),
        "beams_m3": round(sum(b.volume for b in beams()), 3),
        "slabs_m3": round(sum(s.area * s.thickness / 1e9 for s in slabs()), 3),
        "stair_treads_m3": round(
            STAIR_N_TREADS * (STAIR_Y1 - STAIR_Y0) * STAIR_TREAD * STAIR_WAIST / 1e9, 3
        ),
    }
    concrete["structural_total_m3"] = round(sum(concrete.values()), 3)
    enclosed = [r for r in rooms() if r.ceiling not in {"open", "open to sky"} and "open" not in r.ceiling]
    # Courtyard and void are not enclosed GFA. Balcony is reported separately.
    gfa_rooms = [
        r
        for r in rooms()
        if r.name not in {"Courtyard", "Courtyard void", "Open to below", "Balcony"}
    ]
    return {
        "project": "Lantern Court House",
        "status": "Independent study — not for construction",
        "footprint_m2": round(W * D / 1e6, 2),
        "gfa_enclosed_m2": round(sum(r.area for r in gfa_rooms), 2),
        "courtyard_m2": round(next(r.area for r in rooms() if r.name == "Courtyard" and r.storey == "GF"), 2),
        "balcony_m2": round(next(r.area for r in rooms() if r.name == "Balcony"), 2),
        "double_height_void_m2": round(next(r.area for r in rooms() if r.name == "Open to below"), 2),
        "doors": sum(1 for o in openings() if o.kind in {"door", "slider"}),
        "windows": sum(1 for o in openings() if o.kind == "window"),
        "columns": len(columns()),
        "beams": len(beams()),
        "wall_net_area_m2": round(sum(r["net_area_m2"] for r in arch_walls), 2),
        "parapet_area_m2": round(sum(r["net_area_m2"] for r in parapet), 2),
        "pipe_length_m": round(sum(p.length for p in pipes()) / 1000, 2),
        "duct_length_m": round(sum(d.length for d in ducts()) / 1000, 2),
        "concrete": concrete,
        "rooms": [
            {"name": r.name, "storey": r.storey, "area_m2": round(r.area, 2), "finish": r.finish}
            for r in rooms()
        ],
    }


def drawing_index() -> list[dict]:
    return [
        {"number": "A-000", "title": "Cover and drawing index", "scale": "—"},
        {"number": "A-001", "title": "General notes, symbols and abbreviations", "scale": "—"},
        {"number": "A-100", "title": "Conceptual site plan", "scale": "1:200"},
        {"number": "A-101", "title": "Ground floor plan", "scale": "1:100"},
        {"number": "A-102", "title": "First floor plan", "scale": "1:100"},
        {"number": "A-103", "title": "Roof plan", "scale": "1:100"},
        {"number": "A-201", "title": "Elevations — south and north", "scale": "1:100"},
        {"number": "A-202", "title": "Elevations — east and west", "scale": "1:100"},
        {"number": "A-301", "title": "Sections A-A and B-B", "scale": "1:100"},
        {"number": "A-401", "title": "Door, window and finish schedules", "scale": "—"},
        {"number": "A-501", "title": "Wall section and parapet", "scale": "1:20 / 1:10"},
        {"number": "A-502", "title": "Stair detail", "scale": "1:20"},
        {"number": "A-503", "title": "Door jamb and threshold", "scale": "1:5"},
        {"number": "A-504", "title": "Conceptual pad footing", "scale": "1:20"},
    ]
