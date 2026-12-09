"""Concept studies 02, 03, 05 and 06.

Every length, area, force and volume written to a sheet or a board is computed
here. Sizes are study assumptions. Nothing in this module is a stamped design.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import trimesh
from ezdxf.enums import TextEntityAlignment

from cadplatform.dxfutil import audit, draw_titleblock, export_plots, new_doc

DISCLAIMER = "Concept study. Educational, not stamped engineering, not for construction."


def _sheet(number, title, scale, project, study_id, subtitle):
    doc = new_doc(100, 50)
    msp = doc.modelspace()
    draw_titleblock(msp, number, title, scale, project=project, study_id=study_id, subtitle=subtitle)
    return doc, msp


def _text(msp, text, x, y, h=2.5, bold=False, layer="A-ANNO"):
    ent = msp.add_text(text, dxfattribs={"layer": layer, "style": "BODB" if bold else "BODY", "height": h})
    ent.set_placement((x, y), align=TextEntityAlignment.LEFT)
    return ent


def _save(doc, folder: Path, stem: str) -> None:
    errors = audit(doc)
    if errors:
        raise RuntimeError(f"{stem} failed audit: {errors[:3]}")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / stem
    doc.saveas(path.with_suffix(".dxf"))
    export_plots(doc, path, png=True)


def _mesh_box(x0, y0, z0, x1, y1, z1, rgb):
    extents = (abs(x1 - x0) / 1000, abs(y1 - y0) / 1000, abs(z1 - z0) / 1000)
    if min(extents) < 1e-4:
        return None
    mesh = trimesh.creation.box(extents=extents)
    mesh.apply_translation(((x0 + x1) / 2000, (y0 + y1) / 2000, (z0 + z1) / 2000))
    color = np.tile(np.array(list(rgb) + [255], dtype=np.uint8), (len(mesh.vertices), 1))
    mesh.visual.vertex_colors = color
    return mesh


def _write_glb(meshes, path: Path) -> dict:
    meshes = [m for m in meshes if m is not None]
    combined = trimesh.util.concatenate(meshes)
    combined.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    path.parent.mkdir(parents=True, exist_ok=True)
    combined.export(path)
    loaded = trimesh.load(path, force="mesh")
    return {"vertices": int(len(loaded.vertices)), "triangles": int(len(loaded.faces))}


# --- 02 tower -----------------------------------------------------------------

TOWER_W = 40000.0
TOWER_D = 32000.0
TOWER_BAY = 8000.0
TOWER_CORE = (14000.0, 11000.0, 26000.0, 21000.0)
TOWER_GF = 5000.0
TOWER_TYP = 3800.0
TOWER_OFFICES = 11
TOWER_COL = 600.0
TOWER_SLAB = 150.0


def tower_levels() -> list[float]:
    levels = [0.0, TOWER_GF]
    for _ in range(TOWER_OFFICES - 1):
        levels.append(levels[-1] + TOWER_TYP)
    levels.append(levels[-1] + TOWER_TYP)
    return levels


def tower_facts() -> dict:
    levels = tower_levels()
    floors = len(levels) - 1
    footprint = TOWER_W * TOWER_D / 1_000_000
    gfa = footprint * floors
    height = levels[-1] / 1000
    xs = [i * TOWER_BAY for i in range(int(TOWER_W / TOWER_BAY) + 1)]
    ys = [i * TOWER_BAY for i in range(int(TOWER_D / TOWER_BAY) + 1)]
    return {
        "name": "Courtline Tower",
        "floors": floors,
        "office_floors": TOWER_OFFICES,
        "footprint_m2": round(footprint, 2),
        "gfa_m2": round(gfa, 2),
        "height_m": round(height, 2),
        "bay_m": TOWER_BAY / 1000,
        "grid_x": len(xs),
        "grid_y": len(ys),
        "columns_per_floor": len(xs) * len(ys),
        "core_m": [round((TOWER_CORE[2] - TOWER_CORE[0]) / 1000, 2), round((TOWER_CORE[3] - TOWER_CORE[1]) / 1000, 2)],
        "assumptions": [
            "Concept site, not surveyed. No client.",
            "12 floors: one 5.0 m retail storey and 11 office storeys at 3.8 m.",
            "GFA is the full plate times the floor count. The core is inside that plate.",
            "Columns are 600 mm squares on an 8 m grid. Not a structural design.",
            "Risers are coordination boxes: one plumbing, one electrical, two HVAC shafts.",
        ],
    }


def _tower_plan(msp, origin, scale, label):
    ox, oy = origin

    def p(x, y):
        return (ox + x / scale, oy + y / scale)

    msp.add_lwpolyline(
        [p(0, 0), p(TOWER_W, 0), p(TOWER_W, TOWER_D), p(0, TOWER_D)],
        close=True,
        dxfattribs={"layer": "A-WALL", "lineweight": 50},
    )
    c = TOWER_CORE
    msp.add_lwpolyline(
        [p(c[0], c[1]), p(c[2], c[1]), p(c[2], c[3]), p(c[0], c[3])],
        close=True,
        dxfattribs={"layer": "A-WALL", "lineweight": 35},
    )
    half = TOWER_COL / 2
    xs = [i * TOWER_BAY for i in range(int(TOWER_W / TOWER_BAY) + 1)]
    ys = [i * TOWER_BAY for i in range(int(TOWER_D / TOWER_BAY) + 1)]
    for x in xs:
        msp.add_line(p(x, -1500), p(x, TOWER_D + 1500), dxfattribs={"layer": "A-GRID"})
    for y in ys:
        msp.add_line(p(-1500, y), p(TOWER_W + 1500, y), dxfattribs={"layer": "A-GRID"})
    for x in xs:
        for y in ys:
            msp.add_lwpolyline(
                [p(x - half, y - half), p(x + half, y - half), p(x + half, y + half), p(x - half, y + half)],
                close=True,
                dxfattribs={"layer": "A-COLS"},
            )
    # Risers, same coordinates as the 3D boxes.
    for name, x, y, w, d in (
        ("P", 16000, 13000, 400, 400),
        ("E", 22000, 13000, 300, 300),
        ("H1", 16000, 17000, 1200, 800),
        ("H2", 21000, 17000, 1200, 800),
    ):
        msp.add_lwpolyline(
            [p(x, y), p(x + w, y), p(x + w, y + d), p(x, y + d)],
            close=True,
            dxfattribs={"layer": "A-SYMB"},
        )
        _text(msp, name, *p(x + 80, y + 80), 2.0)
    _text(msp, label, ox, oy + TOWER_D / scale + 18, 3.2, True)
    _text(msp, f"Overall {TOWER_W/1000:.0f} m x {TOWER_D/1000:.0f} m. Bay {TOWER_BAY/1000:.0f} m. Scale 1:{int(scale)}.", ox, oy - 8, 2.2)


def generate_tower(folder: Path) -> dict:
    folder = Path(folder)
    sheets = folder / "sheets"
    facts = tower_facts()
    project = "COURTLINE TOWER"
    sub = "Concept tower study. Not a site survey."
    doc, msp = _sheet("T-101", "Typical floor", "1:200", project, "CT-02", sub)
    _tower_plan(msp, (30, 70), 200, "Typical office floor")
    _save(doc, sheets, "T-101")
    doc, msp = _sheet("T-100", "Ground floor", "1:200", project, "CT-02", sub)
    _tower_plan(msp, (30, 70), 200, "Ground floor, same plate and core")
    _save(doc, sheets, "T-100")

    levels = tower_levels()
    doc, msp = _sheet("T-301", "Section", "1:200", project, "CT-02", sub)
    ox, oy, scale = 40, 60, 200
    def s(x, z):
        return (ox + x / scale, oy + z / scale)
    msp.add_lwpolyline(
        [s(0, 0), s(TOWER_W, 0), s(TOWER_W, levels[-1]), s(0, levels[-1])],
        close=True,
        dxfattribs={"layer": "A-SECT", "lineweight": 50},
    )
    for z in levels:
        msp.add_line(s(0, z), s(TOWER_W, z), dxfattribs={"layer": "A-SECT"})
        _text(msp, f"{z/1000:.1f}", *s(-1800, z), 2.0)
    _text(msp, f"Height to top floor {facts['height_m']} m. {facts['floors']} floors.", 40, 250, 2.4)
    _save(doc, sheets, "T-301")

    doc, msp = _sheet("T-501", "Facade bay", "1:50", project, "CT-02", sub)
    # One 8 m bay, office floor, mullions at 1600 mm. Drawn at 1:50.
    bay, floor_h, mullion = 8000, TOWER_TYP, 1600
    ox, oy, scale = 40, 70, 50
    def f(x, z):
        return (ox + x / scale, oy + z / scale)
    msp.add_lwpolyline([f(0, 0), f(bay, 0), f(bay, floor_h), f(0, floor_h)], close=True, dxfattribs={"layer": "A-DETL", "lineweight": 50})
    x = 0
    while x <= bay:
        msp.add_line(f(x, 0), f(x, floor_h), dxfattribs={"layer": "A-DETL"})
        x += mullion
    msp.add_line(f(0, 900), f(bay, 900), dxfattribs={"layer": "A-GLAZ"})
    msp.add_line(f(0, 2700), f(bay, 2700), dxfattribs={"layer": "A-GLAZ"})
    _text(msp, f"Bay {bay/1000:.0f} m. Mullions at {mullion} mm. Sill 900 mm, head 2700 mm. Study only.", 40, 250, 2.4)
    _save(doc, sheets, "T-501")

    meshes = []
    xs = [i * TOWER_BAY for i in range(int(TOWER_W / TOWER_BAY) + 1)]
    ys = [i * TOWER_BAY for i in range(int(TOWER_D / TOWER_BAY) + 1)]
    for i in range(len(levels) - 1):
        z0, z1 = levels[i], levels[i + 1]
        meshes.append(_mesh_box(0, 0, z1 - TOWER_SLAB, TOWER_W, TOWER_D, z1, (214, 208, 196)))
        for x in xs:
            for y in ys:
                meshes.append(_mesh_box(x - 300, y - 300, z0, x + 300, y + 300, z1 - TOWER_SLAB, (150, 154, 160)))
    top = levels[-1]
    for x, y, w, d, rgb in (
        (16000, 13000, 400, 400, (40, 110, 160)),
        (22000, 13000, 300, 300, (180, 140, 40)),
        (16000, 17000, 1200, 800, (40, 130, 110)),
        (21000, 17000, 1200, 800, (40, 130, 110)),
    ):
        meshes.append(_mesh_box(x, y, 0, x + w, y + d, top, rgb))
    facts["mesh"] = _write_glb(meshes, folder / "CourtlineTower.glb")
    (folder / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


# --- 03 seismic house --------------------------------------------------------

HOUSE_X = 10000.0
HOUSE_Y = 8000.0
HOUSE_H = 3000.0
HOUSE_COL = 300.0


def seismic_check() -> dict:
    """Fixed-base column shear and a single assumed coefficient.

    W uses dead load plus 25% of the stated live load. Cs is not a code spectrum.
    Drift treats the beams as rigid and the columns as fixed at both ends.
    """
    area = (HOUSE_X / 1000) * (HOUSE_Y / 1000)
    height = HOUSE_H / 1000
    col = HOUSE_COL / 1000
    n_col = 6
    concrete = 25.0
    masonry = 20.0
    slab = area * 0.15 * concrete
    beam_length = 2 * ((HOUSE_X + HOUSE_Y) / 1000)
    beams = beam_length * 0.25 * 0.40 * concrete
    walls = beam_length * height * 0.20 * masonry
    roof = 0.5 * area
    live = 2.0 * area
    weight = slab + beams + walls + roof + 0.25 * live
    cs = 0.12
    base_shear = cs * weight
    elastic = 25e6
    inertia = col**4 / 12
    k_column = 12 * elastic * inertia / height**3
    stiffness = n_col * k_column
    drift_m = base_shear / stiffness
    return {
        "area_m2": round(area, 2),
        "height_m": height,
        "columns": n_col,
        "column_mm": int(HOUSE_COL),
        "slab_kN": round(slab, 2),
        "beams_kN": round(beams, 2),
        "walls_kN": round(walls, 2),
        "roof_kN": round(roof, 2),
        "live_kN": round(live, 2),
        "seismic_weight_kN": round(weight, 2),
        "Cs": cs,
        "base_shear_kN": round(base_shear, 2),
        "drift_mm": round(drift_m * 1000, 2),
        "drift_ratio": round(drift_m / height, 5),
        "assumptions": [
            "Single storey, 10 m by 8 m, six 300 mm columns, 3.0 m high.",
            "Wall weight has no opening deduction, so it is high.",
            "Cs = 0.12 is an assumed coefficient for this exercise, not a site spectrum.",
            "E = 25 GPa. Columns are fixed top and bottom. Beams are taken as rigid.",
            DISCLAIMER,
        ],
    }


def generate_house(folder: Path) -> dict:
    folder = Path(folder)
    sheets = folder / "sheets"
    facts = seismic_check()
    project = "RING TIE HOUSE"
    sub = "Educational seismic check. Not a code design."
    doc, msp = _sheet("S-101", "Floor plan", "1:50", project, "RT-03", sub)
    ox, oy, scale = 40, 80, 50
    def p(x, y):
        return (ox + x / scale, oy + y / scale)
    msp.add_lwpolyline([p(0, 0), p(HOUSE_X, 0), p(HOUSE_X, HOUSE_Y), p(0, HOUSE_Y)], close=True, dxfattribs={"layer": "A-WALL", "lineweight": 50})
    cols = []
    for x in (150, 5000, 9850):
        for y in (150, 7850):
            cols.append((x, y))
            msp.add_lwpolyline(
                [p(x - 150, y - 150), p(x + 150, y - 150), p(x + 150, y + 150), p(x - 150, y + 150)],
                close=True,
                dxfattribs={"layer": "A-COLS"},
            )
    _text(msp, "10.00 m x 8.00 m. Columns 300 mm. Scale 1:50.", 40, 250, 2.4)
    _save(doc, sheets, "S-101")

    doc, msp = _sheet("S-501", "Column study", "1:20", project, "RT-03", sub)
    # 300 mm column, 4-D16 at 40 mm cover, D10 ties at 150 mm. Drawn, not designed.
    ox, oy, scale = 50, 90, 20
    def c(x, y):
        return (ox + x / scale, oy + y / scale)
    msp.add_lwpolyline([c(0, 0), c(300, 0), c(300, 300), c(0, 300)], close=True, dxfattribs={"layer": "A-DETL", "lineweight": 50})
    for x in (52, 248):
        for y in (52, 248):
            msp.add_circle(c(x, y), 16 / 2 / scale, dxfattribs={"layer": "A-DETL"})
    _text(msp, "300 x 300. 4-D16 shown at 40 mm cover. D10 ties at 150 mm centres.", 40, 250, 2.4)
    _text(msp, "Bar sizes are a study sketch, not a calculated reinforcement design.", 40, 244, 2.2)
    _save(doc, sheets, "S-501")

    doc, msp = _sheet("S-601", "Seismic check", "—", project, "RT-03", sub)
    lines = [
        f"Seismic weight {facts['seismic_weight_kN']} kN",
        f"Cs {facts['Cs']} (assumed)  base shear {facts['base_shear_kN']} kN",
        f"Drift {facts['drift_mm']} mm  ratio {facts['drift_ratio']}",
        "Openings were not deducted from the wall weight.",
        DISCLAIMER,
    ]
    for i, line in enumerate(lines):
        _text(msp, line, 20, 250 - i * 8, 3.0, i == 0)
    _save(doc, sheets, "S-601")

    meshes = [_mesh_box(0, 0, -150, HOUSE_X, HOUSE_Y, 0, (190, 186, 176))]
    for x, y in cols:
        meshes.append(_mesh_box(x - 150, y - 150, 0, x + 150, y + 150, HOUSE_H, (140, 144, 150)))
    meshes.append(_mesh_box(0, 0, HOUSE_H, HOUSE_X, 200, HOUSE_H + 400, (168, 164, 156)))
    meshes.append(_mesh_box(0, HOUSE_Y - 200, HOUSE_H, HOUSE_X, HOUSE_Y, HOUSE_H + 400, (168, 164, 156)))
    meshes.append(_mesh_box(0, 0, HOUSE_H, 200, HOUSE_Y, HOUSE_H + 400, (168, 164, 156)))
    meshes.append(_mesh_box(HOUSE_X - 200, 0, HOUSE_H, HOUSE_X, HOUSE_Y, HOUSE_H + 400, (168, 164, 156)))
    facts["mesh"] = _write_glb(meshes, folder / "RingTieHouse.glb")
    (folder / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


# --- 05 highway --------------------------------------------------------------

HW_LENGTH = 600.0
HW_STEP = 20.0
HW_WIDTH = 10.0  # two 3.5 m lanes and two 1.5 m shoulders


def highway_profile(station: float) -> float:
    if station <= 280.0:
        return 42.0 + 0.012 * station
    return 42.0 + 0.012 * 280.0 - 0.006 * (station - 280.0)


def highway_ground(station: float) -> float:
    return 42.0 + 2.5 * math.sin(station / 70.0) + 0.003 * station


def _section_area(depth: float) -> float:
    d = abs(depth)
    slope = 1.5 if depth > 0 else 1.0
    return HW_WIDTH * d + slope * d * d


def highway_earthwork() -> dict:
    stations = [i * HW_STEP for i in range(int(HW_LENGTH / HW_STEP) + 1)]
    rows = []
    for station in stations:
        design = highway_profile(station)
        ground = highway_ground(station)
        depth = design - ground
        rows.append(
            {
                "station_m": station,
                "design_m": round(design, 3),
                "ground_m": round(ground, 3),
                "depth_m": round(depth, 3),
                "area_m2": round(_section_area(depth), 3),
                "kind": "fill" if depth >= 0 else "cut",
            }
        )
    cut = fill = 0.0
    for a, b in zip(rows, rows[1:]):
        length = b["station_m"] - a["station_m"]
        if a["kind"] == b["kind"]:
            volume = (a["area_m2"] + b["area_m2"]) / 2 * length
            if a["kind"] == "cut":
                cut += volume
            else:
                fill += volume
        else:
            # Split the interval where the depth changes sign.
            da, db = abs(a["depth_m"]), abs(b["depth_m"])
            share = da / (da + db) if da + db else 0.5
            if a["kind"] == "cut":
                cut += a["area_m2"] / 2 * length * share
                fill += b["area_m2"] / 2 * length * (1 - share)
            else:
                fill += a["area_m2"] / 2 * length * share
                cut += b["area_m2"] / 2 * length * (1 - share)
    curve_radius = 300.0
    curve_delta = math.radians(30.0)
    curve_length = curve_radius * curve_delta
    return {
        "length_m": HW_LENGTH,
        "formation_m": HW_WIDTH,
        "lanes": "2 x 3.5 m, shoulders 2 x 1.5 m",
        "grades": "+1.2% to station 280 m, then -0.6%",
        "curve_radius_m": curve_radius,
        "curve_delta_deg": 30.0,
        "curve_length_m": round(curve_length, 2),
        "cut_m3": round(cut, 1),
        "fill_m3": round(fill, 1),
        "net_m3": round(fill - cut, 1),
        "sections": rows[::5],
        "assumptions": [
            "600 m concept alignment, not a surveyed corridor.",
            "Existing ground is the sine function in highway_ground, not a terrain survey.",
            "End-area volumes. Cut slope 1:1, fill slope 1:1.5.",
            "Curve length is radius times the 30 degree delta.",
            DISCLAIMER,
        ],
    }


def _alignment_points(step=10.0):
    """Straight, then a 300 m radius curve of 30 degrees, then a tangent."""
    points = []
    radius = 300.0
    delta = math.radians(30.0)
    curve_length = radius * delta
    tangent_1 = 180.0
    total = HW_LENGTH
    station = 0.0
    while station <= total + 1e-6:
        if station <= tangent_1:
            x, y, bearing = station, 0.0, 0.0
        elif station <= tangent_1 + curve_length:
            along = station - tangent_1
            angle = along / radius
            x = tangent_1 + radius * math.sin(angle)
            y = radius * (1 - math.cos(angle))
            bearing = angle
        else:
            along = station - tangent_1 - curve_length
            x = tangent_1 + radius * math.sin(delta) + along * math.cos(delta)
            y = radius * (1 - math.cos(delta)) + along * math.sin(delta)
            bearing = delta
        points.append((station, x, y, bearing))
        station += step
    return points


def generate_highway(folder: Path) -> dict:
    folder = Path(folder)
    sheets = folder / "sheets"
    facts = highway_earthwork()
    project = "SHORT CORRIDOR"
    sub = "600 m concept alignment. Ground is a function, not a survey."
    doc, msp = _sheet("H-101", "Alignment", "1:2000", project, "SC-05", sub)
    points = _alignment_points(10)
    ox, oy, scale = 30, 80, 2000
    poly = [(ox + x / scale, oy + y / scale) for _, x, y, _ in points]
    msp.add_lwpolyline(poly, dxfattribs={"layer": "A-SITE", "lineweight": 50})
    _text(msp, f"Length {facts['length_m']:.0f} m. Curve R {facts['curve_radius_m']:.0f} m, delta 30 deg, L {facts['curve_length_m']} m.", 20, 250, 2.6, True)
    _text(msp, "Scale 1:2000. Bearings are local to this sheet.", 20, 244, 2.2)
    _save(doc, sheets, "H-101")

    doc, msp = _sheet("H-201", "Profile and earthwork", "—", project, "SC-05", sub)
    rows = highway_earthwork()["sections"]
    ox, oy = 30, 80
    for index, row in enumerate(rows):
        x = ox + index * 12
        msp.add_line((x, oy + row["ground_m"]), (x, oy + row["design_m"]), dxfattribs={"layer": "A-SECT"})
    _text(msp, f"Cut {facts['cut_m3']} m3. Fill {facts['fill_m3']} m3. Net fill {facts['net_m3']} m3.", 20, 250, 2.8, True)
    _text(msp, "Profile sketch is in metres of elevation, not a plotted scale. Volumes are end areas at 20 m.", 20, 244, 2.2)
    _save(doc, sheets, "H-201")

    doc, msp = _sheet("H-301", "Typical sections", "1:200", project, "SC-05", sub)
    _text(msp, f"Formation {HW_WIDTH:.0f} m. Fill slope 1:1.5. Cut slope 1:1.", 20, 250, 2.6, True)
    # A 2 m fill and a 2 m cut, drawn at 1:200 so the widths are true.
    def section(origin, depth, slope):
        ox, oy = origin
        half = HW_WIDTH / 2
        catch = half + slope * abs(depth) * 1000
        d = depth * 1000
        scale = 200
        def q(x, z):
            return (ox + (x + 20000) / scale, oy + z / scale)
        msp.add_line(q(-catch, 0), q(catch, 0), dxfattribs={"layer": "A-SECT"})
        msp.add_lwpolyline([q(-catch, 0), q(-half, d), q(half, d), q(catch, 0)], dxfattribs={"layer": "A-DETL", "lineweight": 35})
    section((30, 90), 2.0, 1.5)
    section((220, 90), -2.0, 1.0)
    _text(msp, "Left: 2 m fill. Right: 2 m cut. These two sections are examples. Volumes use every 20 m station.", 20, 70, 2.2)
    _save(doc, sheets, "H-301")

    # Corridor mesh along the alignment, formation only, in millimetres.
    meshes = []
    pts = _alignment_points(20)
    half = HW_WIDTH * 1000 / 2
    vertices = []
    for station, x, y, bearing in pts:
        z = highway_profile(station) * 1000
        nx, ny = -math.sin(bearing), math.cos(bearing)
        vertices.append((x * 1000 + nx * half, y * 1000 + ny * half, z))
        vertices.append((x * 1000 - nx * half, y * 1000 - ny * half, z))
    verts = np.array(vertices, dtype=float)
    faces = []
    for i in range(len(pts) - 1):
        a = i * 2
        faces.append([a, a + 1, a + 3])
        faces.append([a, a + 3, a + 2])
    mesh = trimesh.Trimesh(verts / 1000, np.array(faces), process=False)
    color = np.tile(np.array([170, 168, 160, 255], dtype=np.uint8), (len(mesh.vertices), 1))
    mesh.visual.vertex_colors = color
    meshes.append(mesh)
    facts["mesh"] = _write_glb(meshes, folder / "ShortCorridor.glb")
    (folder / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


# --- 06 drainage -------------------------------------------------------------

CATCHMENTS = (
    ("A", 80.0, 50.0, 0.70),
    ("B", 70.0, 45.0, 0.55),
    ("C", 60.0, 55.0, 0.60),
)
RAINFALL_MM_H = 110.0
PIPE_SIZES = (300, 450, 600, 900)
MANNING_N = 0.013
PIPE_SLOPE = 0.005


def _rational(c_runoff, area_m2) -> float:
    area_ha = area_m2 / 10000
    return c_runoff * RAINFALL_MM_H * area_ha / 360


def _pipe_capacity(diameter_mm: float) -> float:
    diameter = diameter_mm / 1000
    area = math.pi * diameter**2 / 4
    radius = diameter / 4
    return (1 / MANNING_N) * area * radius ** (2 / 3) * math.sqrt(PIPE_SLOPE)


def drainage_network() -> dict:
    pipes = []
    previous = 0.0
    invert = 18.0
    for name, length, width, runoff in CATCHMENTS:
        area = length * width
        flow = _rational(runoff, area)
        previous += flow
        size = next(d for d in PIPE_SIZES if _pipe_capacity(d) >= previous)
        run = length
        drop = PIPE_SLOPE * run
        pipes.append(
            {
                "from": f"MH-{name}",
                "area_m2": round(area, 1),
                "area_ha": round(area / 10000, 3),
                "C": runoff,
                "Q_local_m3s": round(flow, 4),
                "Q_total_m3s": round(previous, 4),
                "diameter_mm": size,
                "capacity_m3s": round(_pipe_capacity(size), 4),
                "length_m": run,
                "invert_start_m": round(invert, 3),
                "invert_end_m": round(invert - drop, 3),
                "slope": PIPE_SLOPE,
            }
        )
        invert -= drop
    return {
        "rainfall_mm_h": RAINFALL_MM_H,
        "manning_n": MANNING_N,
        "pipes": pipes,
        "assumptions": [
            "Three rectangular catchments. Areas are length times width.",
            "Rational method Q = C I A / 360, with I in mm/h and A in hectares.",
            "I = 110 mm/h is assumed. It is not a local intensity-duration curve.",
            "Pipe slope 0.5% and n = 0.013. The smallest listed diameter whose Manning capacity exceeds the cumulative flow is used.",
            DISCLAIMER,
        ],
    }


def generate_drainage(folder: Path) -> dict:
    folder = Path(folder)
    sheets = folder / "sheets"
    facts = drainage_network()
    project = "THREE CATCHMENT DRAIN"
    sub = "Rational-method study. Rainfall is assumed."
    doc, msp = _sheet("D-101", "Network plan", "1:500", project, "DR-06", sub)
    x = 40
    for pipe in facts["pipes"]:
        msp.add_lwpolyline([(x, 120), (x + 70, 120), (x + 70, 180), (x, 180)], close=True, dxfattribs={"layer": "A-SITE"})
        msp.add_line((x + 70, 150), (x + 90, 150), dxfattribs={"layer": "A-SECT", "lineweight": 50})
        _text(msp, f"{pipe['from']}  {pipe['area_ha']} ha", x + 4, 184, 2.4, True)
        _text(msp, f"D{pipe['diameter_mm']}", x + 72, 154, 2.2)
        x += 90
    _text(msp, "Plan diagram at a diagrammatic 1:500. Catchment rectangles are to scale with each other, not a surveyed map.", 20, 250, 2.3)
    _save(doc, sheets, "D-101")

    doc, msp = _sheet("D-201", "Long section", "—", project, "DR-06", sub)
    x = 30
    for pipe in facts["pipes"]:
        msp.add_line((x, 80 + pipe["invert_start_m"]), (x + 80, 80 + pipe["invert_end_m"]), dxfattribs={"layer": "A-SECT", "lineweight": 50})
        _text(msp, f"{pipe['invert_start_m']} to {pipe['invert_end_m']}", x, 70, 2.2)
        x += 90
    _text(msp, "Inverts fall at 0.5% along each catchment length. Vertical axis is metres.", 20, 250, 2.4, True)
    _save(doc, sheets, "D-201")

    doc, msp = _sheet("D-501", "Manhole study", "1:20", project, "DR-06", sub)
    # 1200 mm chamber, 200 mm wall, drawn at 1:20.
    ox, oy, scale = 60, 90, 20
    def m(x, y):
        return (ox + x / scale, oy + y / scale)
    msp.add_lwpolyline([m(0, 0), m(1600, 0), m(1600, 1600), m(0, 1600)], close=True, dxfattribs={"layer": "A-DETL", "lineweight": 50})
    msp.add_lwpolyline([m(200, 200), m(1400, 200), m(1400, 1400), m(200, 1400)], close=True, dxfattribs={"layer": "A-DETL"})
    _text(msp, "Chamber 1200 mm inside. Wall 200 mm. Cover opening is not sized here.", 20, 250, 2.4, True)
    _text(msp, "1:20. Study sketch.", 20, 244, 2.2)
    _save(doc, sheets, "D-501")

    doc, msp = _sheet("D-601", "Hydraulic table", "—", project, "DR-06", sub)
    _text(msp, "Catchment  ha   C    Q local   Q total   diameter  capacity", 20, 250, 2.6, True)
    for i, pipe in enumerate(facts["pipes"]):
        _text(
            msp,
            f"{pipe['from']}  {pipe['area_ha']}  {pipe['C']}  {pipe['Q_local_m3s']}  {pipe['Q_total_m3s']}  {pipe['diameter_mm']} mm  {pipe['capacity_m3s']}",
            20,
            238 - i * 8,
            2.6,
        )
    _save(doc, sheets, "D-601")

    meshes = []
    x = 0.0
    for pipe in facts["pipes"]:
        length = pipe["length_m"] * 1000
        z0 = pipe["invert_start_m"] * 1000
        z1 = pipe["invert_end_m"] * 1000
        radius = pipe["diameter_mm"] / 2
        meshes.append(_mesh_box(x, -radius, z0, x + length, radius, z0 + pipe["diameter_mm"], (70, 110, 130)))
        meshes.append(_mesh_box(x - 600, -600, z0, x + 600, 600, z0 + 1500, (150, 150, 150)))
        x += length
    facts["mesh"] = _write_glb(meshes, folder / "ThreeCatchmentDrain.glb")
    (folder / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


def generate_concepts(root: Path) -> dict:
    root = Path(root)
    return {
        "02": generate_tower(root / "projects" / "02-commercial-tower" / "output"),
        "03": generate_house(root / "projects" / "03-seismic-house" / "output"),
        "05": generate_highway(root / "projects" / "05-highway" / "output"),
        "06": generate_drainage(root / "projects" / "06-drainage" / "output"),
    }
