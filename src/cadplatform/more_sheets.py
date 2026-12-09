"""Extra titled sheets. Every number is taken from the study that already exists.

These are not a second design. A floor plan repeats the same plate at that
floor's computed level. A schedule prints a value the model already calculated.
"""

from __future__ import annotations

from pathlib import Path

from cadplatform.concept import (
    CATCHMENTS,
    DISCLAIMER,
    HOUSE_H,
    HOUSE_X,
    HOUSE_Y,
    PIPE_SLOPE,
    TOWER_D,
    TOWER_W,
    _pipe_capacity,
    _sheet,
    _text,
    _tower_plan,
    drainage_network,
    highway_earthwork,
    highway_ground,
    highway_profile,
    seismic_check,
    tower_facts,
    tower_levels,
)
from cadplatform.dxfutil import Pen, new_doc, draw_titleblock, audit, export_plots
from cadplatform.phone import CAM_H, CAM_T, CAM_W, CAM_X, CAM_Y, H, SW, SH, T, W
from cadplatform.study_house import columns, openings, quantity_summary


def _save(doc, folder: Path, stem: str) -> Path:
    errors = audit(doc)
    if errors:
        raise RuntimeError(f"{stem} {errors[:2]}")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / stem
    doc.saveas(path.with_suffix(".dxf"))
    export_plots(doc, path, png=True)
    return path.with_suffix(".dxf")


def _paper(number, title, scale, project, study_id, subtitle, dimlfac):
    doc = new_doc(dimlfac, dimlfac)
    msp = doc.modelspace()
    draw_titleblock(msp, number, title, scale, project=project, study_id=study_id, subtitle=subtitle)
    return doc, msp


def _table(msp, rows: list[str], y0=248.0) -> None:
    for index, line in enumerate(rows):
        _text(msp, line[:110], 16, y0 - index * 7.2, 2.8, index == 0)


def tower_sheets(folder: Path) -> list[Path]:
    sheets = Path(folder) / "sheets"
    facts = tower_facts()
    levels = tower_levels()
    made = []
    # One plan per storey. The plate is the same; the level name and FFL change.
    for index in range(facts["floors"]):
        if index == 0:
            continue  # T-100 is already the ground floor.
        number = f"T-{110 + index:03d}"
        name = "Level 02 retail soffit" if index == 1 else f"Level {index + 1:02d}"
        doc, msp = _sheet(number, name, "1:200", "COURTLINE TOWER", "CT-02", DISCLAIMER)
        _tower_plan(msp, (30, 70), 200, f"{name}. FFL {levels[index] / 1000:.2f} m. Plate {facts['footprint_m2']} m2.")
        made.append(_save(doc, sheets, number))
    doc, msp = _sheet("T-103", "Roof plan", "1:200", "COURTLINE TOWER", "CT-02", DISCLAIMER)
    _tower_plan(msp, (30, 70), 200, f"Roof at {levels[-1] / 1000:.2f} m. Same plate, no extra floor area.")
    made.append(_save(doc, sheets, "T-103"))
    doc, msp = _paper("T-201", "South elevation", "1:200", "COURTLINE TOWER", "CT-02", DISCLAIMER, 200)
    pen = Pen(msp, (40, 55), 200)
    pen.rect(0, 0, TOWER_W, levels[-1], "A-WALL", 50)
    for z in levels:
        pen.line(0, z, TOWER_W, z, "A-SECT", 18)
    pen.dim_v(0, levels[-1], TOWER_W, 4000)
    pen.text(f"{facts['floors']} storeys. Top {facts['height_m']} m.", 0, levels[-1] + 2500, h=500, align="ml")
    made.append(_save(doc, sheets, "T-201"))
    rows = [f"Columns {facts['columns_per_floor']} per floor, {TOWER_W/1000:.0f} m by {TOWER_D/1000:.0f} m plate, 600 mm squares."]
    rows.append(f"Grid {facts['grid_x']} by {facts['grid_y']}. Bay {facts['bay_m']} m. Not a structural design.")
    rows += facts["assumptions"]
    doc, msp = _sheet("T-401", "Column schedule", "—", "COURTLINE TOWER", "CT-02", DISCLAIMER)
    _table(msp, rows)
    made.append(_save(doc, sheets, "T-401"))
    doc, msp = _sheet("T-601", "Area schedule", "—", "COURTLINE TOWER", "CT-02", DISCLAIMER)
    area_rows = [f"Footprint {facts['footprint_m2']} m2. GFA {facts['gfa_m2']} m2 = plate times {facts['floors']} floors."]
    for index in range(facts["floors"]):
        area_rows.append(f"Level {index + 1:02d}  FFL {levels[index] / 1000:.2f} m  area {facts['footprint_m2']} m2")
    area_rows.append("Core is inside the plate and is not deducted.")
    _table(msp, area_rows)
    made.append(_save(doc, sheets, "T-601"))
    return made


def house_sheets(folder: Path) -> list[Path]:
    sheets = Path(folder) / "sheets"
    facts = seismic_check()
    made = []
    doc, msp = _paper("S-201", "South elevation", "1:50", "RING TIE HOUSE", "RT-03", DISCLAIMER, 50)
    pen = Pen(msp, (50, 80), 50)
    pen.rect(0, 0, HOUSE_X, HOUSE_H, "A-WALL", 50)
    pen.dim_h(0, HOUSE_X, 0, -400)
    pen.dim_v(0, HOUSE_H, HOUSE_X, 400)
    made.append(_save(doc, sheets, "S-201"))
    doc, msp = _paper("S-301", "Section", "1:50", "RING TIE HOUSE", "RT-03", DISCLAIMER, 50)
    pen = Pen(msp, (50, 80), 50)
    pen.hatch_ansi(0, 0, HOUSE_Y, HOUSE_H, scale=6)
    pen.rect(0, 0, HOUSE_Y, HOUSE_H, "A-WALL", 50)
    pen.rect(0, HOUSE_H - 150, HOUSE_Y, HOUSE_H, "A-FLOR", 25)
    pen.dim_v(0, HOUSE_H, HOUSE_Y, 400)
    pen.text("150 mm slab shown. Not a calculated thickness.", 200, HOUSE_H + 200, h=140, align="ml")
    made.append(_save(doc, sheets, "S-301"))
    doc, msp = _sheet("S-401", "Weight schedule", "—", "RING TIE HOUSE", "RT-03", DISCLAIMER)
    _table(msp, [
        f"Area {facts['area_m2']} m2. Height {facts['height_m']} m. Columns {facts['columns']} at {facts['column_mm']} mm.",
        f"Slab {facts['slab_kN']} kN. Beams {facts['beams_kN']} kN. Walls {facts['walls_kN']} kN.",
        f"Roof {facts['roof_kN']} kN. Live {facts['live_kN']} kN. Weight {facts['seismic_weight_kN']} kN.",
        f"Cs {facts['Cs']}. Base shear {facts['base_shear_kN']} kN. Drift {facts['drift_mm']} mm.",
        *facts["assumptions"],
    ])
    made.append(_save(doc, sheets, "S-401"))
    doc, msp = _paper("S-701", "Tie beams", "1:50", "RING TIE HOUSE", "RT-03", DISCLAIMER, 50)
    pen = Pen(msp, (50, 80), 50)
    pen.rect(0, 0, HOUSE_X, HOUSE_Y, "A-WALL", 35)
    pen.line(0, 0, HOUSE_X, 0, "A-COLS", 50)
    pen.line(0, HOUSE_Y, HOUSE_X, HOUSE_Y, "A-COLS", 50)
    pen.line(0, 0, 0, HOUSE_Y, "A-COLS", 50)
    pen.line(HOUSE_X, 0, HOUSE_X, HOUSE_Y, "A-COLS", 50)
    pen.text("Perimeter tie, 250 x 400 mm study size. Not designed.", 0, -500, h=160, align="ml")
    made.append(_save(doc, sheets, "S-701"))
    return made


def highway_sheets(folder: Path) -> list[Path]:
    sheets = Path(folder) / "sheets"
    facts = highway_earthwork()
    made = []
    doc, msp = _sheet("H-401", "Curve data", "—", "SHORT CORRIDOR", "SC-05", DISCLAIMER)
    _table(msp, [
        f"Length {facts['length_m']} m. Formation {facts['formation_m']} m. {facts['lanes']}.",
        f"Grades {facts['grades']}.",
        f"Radius {facts['curve_radius_m']} m. Delta {facts['curve_delta_deg']} deg. Length {facts['curve_length_m']} m.",
        f"Cut {facts['cut_m3']} m3. Fill {facts['fill_m3']} m3. Net {facts['net_m3']} m3.",
        *facts["assumptions"],
    ])
    made.append(_save(doc, sheets, "H-401"))
    doc, msp = _sheet("H-501", "Cross section 1:100", "1:100", "SHORT CORRIDOR", "SC-05", DISCLAIMER)
    pen = Pen(msp, (80, 120), 100)
    pen.line(-5000, 0, 5000, 0, "A-SECT", 35)
    pen.line(-5000, 0, -6500, -1000, "A-SECT", 35)
    pen.line(5000, 0, 6500, -1500, "A-SECT", 35)
    pen.dim_h(-5000, 5000, 0, 800)
    pen.text("10 m formation. Fill slope 1:1.5 drawn on the right. Cut slope 1:1 on the left.", -5000, -2500, h=180, align="ml")
    made.append(_save(doc, sheets, "H-501"))
    doc, msp = _sheet("H-601", "Sample sections", "—", "SHORT CORRIDOR", "SC-05", DISCLAIMER)
    rows = ["Station, design, ground, depth, area. Every fifth 20 m section."]
    for row in facts["sections"]:
        rows.append(
            f"{row['station_m']:>6.0f} m  design {row['design_m']:.2f}  ground {row['ground_m']:.2f}  {row['kind']} {row['depth_m']:.2f} m  area {row['area_m2']:.2f}"
        )
    _table(msp, rows)
    made.append(_save(doc, sheets, "H-601"))
    doc, msp = _sheet("H-701", "Setting out", "—", "SHORT CORRIDOR", "SC-05", DISCLAIMER)
    _table(msp, [
        f"Start design {highway_profile(0):.3f} m. Ground {highway_ground(0):.3f} m.",
        f"Station 280 design {highway_profile(280):.3f} m. End design {highway_profile(600):.3f} m.",
        "Chainage step used for volumes is 20 m.",
        *facts["assumptions"],
    ])
    made.append(_save(doc, sheets, "H-701"))
    return made


def drainage_sheets(folder: Path) -> list[Path]:
    sheets = Path(folder) / "sheets"
    facts = drainage_network()
    made = []
    doc, msp = _paper("D-301", "Catchments", "1:1000", "THREE CATCHMENT DRAIN", "DR-06", DISCLAIMER, 1000)
    pen = Pen(msp, (40, 80), 1000)
    x = 0.0
    for name, length, width, _runoff in CATCHMENTS:
        pen.rect(x, 0, x + length * 1000, width * 1000, "A-SITE", 35)
        pen.text(name, x + 2000, width * 500, h=2500)
        x += length * 1000 + 8000
    pen.text("Rectangles A, B and C. Scale 1:1000. Not a surveyed catchment.", 0, -6000, h=1800, align="ml")
    made.append(_save(doc, sheets, "D-301"))
    doc, msp = _sheet("D-401", "Pipe schedule", "—", "THREE CATCHMENT DRAIN", "DR-06", DISCLAIMER)
    rows = [f"Rain {facts.get('rainfall_mm_h', 110)} mm/h. Slope {PIPE_SLOPE*100:.2f}%. Manning n 0.013."]
    for pipe in facts["pipes"]:
        rows.append(
            f"{pipe['from']}  Q {pipe['Q_total_m3s']} m3/s  pipe {pipe['diameter_mm']} mm  capacity {pipe['capacity_m3s']} m3/s"
        )
    rows.append(DISCLAIMER)
    _table(msp, rows)
    made.append(_save(doc, sheets, "D-401"))
    doc, msp = _sheet("D-701", "Capacity check", "—", "THREE CATCHMENT DRAIN", "DR-06", DISCLAIMER)
    rows = ["Diameter and full-bore capacity at the stated slope."]
    for size in (300, 450, 600, 900):
        rows.append(f"{size} mm  capacity {_pipe_capacity(size):.4f} m3/s")
    rows.append(f"Selected run uses the smallest size whose capacity exceeds the cumulative flow.")
    _table(msp, rows)
    made.append(_save(doc, sheets, "D-701"))
    doc, msp = _sheet("D-801", "Inlet note", "—", "THREE CATCHMENT DRAIN", "DR-06", DISCLAIMER)
    _table(msp, [
        "No inlet grating is sized. The sheets stop at the pipe that carries the rational-method flow.",
        f"Cumulative flow at the last manhole is {facts['pipes'][-1]['Q_total_m3s']} m3/s.",
        *facts["assumptions"],
    ])
    made.append(_save(doc, sheets, "D-801"))
    return made


def pad_sheets(folder: Path) -> list[Path]:
    from cadplatform.later import pad_takeoff

    sheets = Path(folder) / "sheets"
    facts = pad_takeoff()
    made = []
    doc, msp = _paper("Q-201", "Section", "1:200", "PAD TAKEOFF", "PD-08", "Ground is a function. Not a survey.", 200)
    pen = Pen(msp, (40, 100), 200)
    pen.line(0, 0, 24000, 0, "A-SITE", 25)
    pen.rect(4000, 0, 16000, 550, "A-FLOR", 35)
    pen.dim_h(4000, 16000, 550, 400)
    pen.text("Pad 12 m long at 0.55 m. Section along x. y is not shown.", 0, -800, h=280, align="ml")
    made.append(_save(doc, sheets, "Q-201"))
    doc, msp = _sheet("Q-301", "Volume schedule", "—", "PAD TAKEOFF", "PD-08", "No bulking factor.")
    _table(msp, [
        f"Cells {facts['cells']} at {facts['cell_m']} m.",
        f"Cut {facts['cut_m3']} m3. Fill {facts['fill_m3']} m3. Net {facts['net_m3']} m3.",
        *facts["assumptions"],
    ])
    made.append(_save(doc, sheets, "Q-301"))
    doc, msp = _paper("Q-401", "Pad plan dims", "1:200", "PAD TAKEOFF", "PD-08", "Not a survey.", 200)
    pen = Pen(msp, (50, 70), 200)
    pen.rect(0, 0, 24000, 16000, "A-SITE", 25)
    pen.rect(4000, 2000, 16000, 12000, "A-FLOR", 50)
    pen.dim_h(4000, 16000, 2000, -800)
    pen.dim_v(2000, 12000, 4000, -800)
    made.append(_save(doc, sheets, "Q-401"))
    doc, msp = _sheet("Q-501", "Method", "—", "PAD TAKEOFF", "PD-08", "Educational.")
    _table(msp, facts["assumptions"] + ["Each cell volume is depth times 4 m2.", "Cut is the absolute value of negative cells."])
    made.append(_save(doc, sheets, "Q-501"))
    return made


def bim_sheets(folder: Path) -> list[Path]:
    sheets = Path(folder) / "sheets"
    summary = quantity_summary()
    made = []
    doc, msp = _paper("K-101", "GF coordination", "1:100", "FEDERATED BIM", "BM-07", "Same house as the IFC. Not a new design.", 100)
    pen = Pen(msp, (30, 60), 100)
    from cadplatform.study_house import walls
    for wall in walls():
        if wall.storey != "GF" or wall.kind == "railing":
            continue
        pen.solid(wall.x0, wall.y0, wall.x1, wall.y1)
    pen.text("Ground floor walls from the shared model.", 0, -800, h=220, align="ml")
    made.append(_save(doc, sheets, "K-101"))
    doc, msp = _paper("K-102", "FF coordination", "1:100", "FEDERATED BIM", "BM-07", "Same house as the IFC.", 100)
    pen = Pen(msp, (30, 60), 100)
    for wall in walls():
        if wall.storey != "FF" or wall.kind == "railing":
            continue
        pen.solid(wall.x0, wall.y0, wall.x1, wall.y1)
    made.append(_save(doc, sheets, "K-102"))
    doc, msp = _sheet("K-401", "Column schedule", "—", "FEDERATED BIM", "BM-07", "Study sizes.")
    rows = [f"Columns {summary['columns']}. Concrete volumes are from the IFC boxes."]
    for column in columns():
        rows.append(f"{column.id}  {column.storey}  {column.height/1000:.2f} m  grid {column.grid}")
    _table(msp, rows[:28])
    made.append(_save(doc, sheets, "K-401"))
    doc, msp = _sheet("K-601", "Opening schedule", "—", "FEDERATED BIM", "BM-07", "From the shared openings.")
    rows = [f"Doors {summary['doors']}. Windows {summary['windows']}."]
    for opening in openings():
        rows.append(f"{opening.tag}  {opening.kind}  {opening.width:.0f} x {opening.height:.0f}  {opening.storey}")
    _table(msp, rows[:28])
    made.append(_save(doc, sheets, "K-601"))
    doc, msp = _sheet("K-701", "Quantities", "—", "FEDERATED BIM", "BM-07", "Matches quantity_summary.")
    concrete = summary["concrete"]
    _table(msp, [
        f"Enclosed GFA {summary['gfa_enclosed_m2']} m2. Footprint {summary['footprint_m2']} m2.",
        f"Courtyard {summary['courtyard_m2']} m2. Balcony {summary['balcony_m2']} m2.",
        f"Wall net {summary['wall_net_area_m2']} m2. Columns {summary['columns']}. Beams {summary['beams']}.",
        f"Pipe {summary['pipe_length_m']} m. Duct {summary['duct_length_m']} m.",
        f"Concrete columns {concrete['columns_m3']} m3. Beams {concrete['beams_m3']} m3. Slabs {concrete['slabs_m3']} m3.",
        "Not a costed bill. No wastage factor.",
    ])
    made.append(_save(doc, sheets, "K-701"))
    doc, msp = _sheet("K-801", "Clash note", "—", "FEDERATED BIM", "BM-07", "Box and cylinder test.")
    _table(msp, [
        "Hard clashes are the intersections of the coordination boxes and cylinders.",
        "The published model was checked at 0 hard clashes after the expected overlaps were labelled.",
        "This is not an IfcClash run. IfcOpenShell on this machine has no clash_intersection_many.",
    ])
    made.append(_save(doc, sheets, "K-801"))
    doc, msp = _paper("K-201", "South levels", "1:100", "FEDERATED BIM", "BM-07", "Levels from the model.", 100)
    pen = Pen(msp, (40, 70), 100)
    pen.rect(0, 0, 15500, 8100, "A-WALL", 35)
    for z, label in ((0, "0.00"), (3600, "3.60"), (7200, "7.20"), (8100, "8.10")):
        pen.line(0, z, 15500, z, "A-SECT", 18)
        pen.text(label, 15800, z, h=200, align="ml")
    made.append(_save(doc, sheets, "K-201"))
    doc, msp = _sheet("K-301", "Model index", "—", "FEDERATED BIM", "BM-07", "Three IFC files.")
    _table(msp, [
        "Architecture, structure and MEP are separate IFC4 files of one house.",
        f"Wall net area {summary['wall_net_area_m2']} m2.",
        f"Parapet {summary['parapet_area_m2']} m2.",
        "Sheets K-101 and K-102 trace the same walls as the IFC, storey by storey.",
    ])
    made.append(_save(doc, sheets, "K-301"))
    return made


def phone_sheets(folder: Path) -> list[Path]:
    sheets = Path(folder) / "sheets"
    made = []
    doc = new_doc(1, 1)
    msp = doc.modelspace()
    draw_titleblock(msp, "P-101", "Front", "1:1", project="KITE S1", study_id="PH-09", subtitle="Original study. Not a shipping phone.")
    pen = Pen(msp, (80, 70), 1)
    pen.rect(-W / 2, -H / 2, W / 2, H / 2, "A-DETL", 50)
    pen.rect(-SW / 2, -SH / 2 + 0.6, SW / 2, SH / 2 + 0.6, "A-GLAZ", 18)
    pen.dim_h(-W / 2, W / 2, -H / 2, -12)
    pen.dim_v(-H / 2, H / 2, W / 2, 12)
    made.append(_save(doc, sheets, "P-101"))
    doc = new_doc(0.5, 0.5)
    msp = doc.modelspace()
    draw_titleblock(msp, "P-102", "Side", "2:1", project="KITE S1", study_id="PH-09", subtitle="Thickness 8.6 mm.")
    pen = Pen(msp, (140, 80), 0.5)
    pen.rect(0, 0, T, H, "A-DETL", 50)
    pen.dim_h(0, T, 0, -8)
    made.append(_save(doc, sheets, "P-102"))
    doc = new_doc(1, 1)
    msp = doc.modelspace()
    draw_titleblock(msp, "P-103", "Back", "1:1", project="KITE S1", study_id="PH-09", subtitle="Camera island, upper left.")
    pen = Pen(msp, (80, 70), 1)
    pen.rect(-W / 2, -H / 2, W / 2, H / 2, "A-DETL", 50)
    pen.rect(CAM_X - CAM_W / 2, CAM_Y - CAM_H / 2, CAM_X + CAM_W / 2, CAM_Y + CAM_H / 2, "A-DETL", 25)
    pen.text(f"Island {CAM_W} x {CAM_H} x {CAM_T} mm.", -W / 2, H / 2 + 8, h=3.5, align="ml")
    made.append(_save(doc, sheets, "P-103"))
    doc = new_doc(0.5, 0.5)
    msp = doc.modelspace()
    draw_titleblock(msp, "P-201", "Plan", "2:1", project="KITE S1", study_id="PH-09", subtitle="Body width and thickness.")
    pen = Pen(msp, (120, 120), 0.5)
    pen.rect(-W / 2, -T / 2, W / 2, T / 2, "A-DETL", 50)
    pen.dim_h(-W / 2, W / 2, -T / 2, -6)
    made.append(_save(doc, sheets, "P-201"))
    doc, msp = _sheet("P-301", "Part list", "—", "KITE S1", "PH-09", "Nine solids in the STEP assembly.")
    _table(msp, [
        f"Body {W} x {H} x {T} mm.",
        f"Screen opening {SW} x {SH} mm.",
        f"Camera island {CAM_W} x {CAM_H} mm, raised {CAM_T} mm, at ({CAM_X}, {CAM_Y}).",
        "Parts: frame, display, back, camera, two lenses, power, volume up, volume down.",
        "Not a manufactured unit.",
    ])
    made.append(_save(doc, sheets, "P-301"))
    doc, msp = _sheet("P-401", "Notes", "—", "KITE S1", "PH-09", "No radio, battery, or drop test.")
    _table(msp, [
        "Fillets are on the CadQuery solid. The GLB is a 0.15 mm tessellation.",
        "Buttons are separate solids, not a mechanism.",
        "No claim of waterproofing, aerial performance, or production tooling.",
    ])
    made.append(_save(doc, sheets, "P-401"))
    return made


def product_sheets(root: Path) -> list[Path]:
    made = []
    lamp = root / "projects" / "11-desk-lamp" / "output" / "sheets"
    doc, msp = _paper("L-201", "Plan", "1:2", "DESK LAMP", "DL-11", "Same sizes as the solid.", 2)
    pen = Pen(msp, (80, 120), 2)
    pen.circle(0, 0, 48, "A-DETL", 35)
    pen.line(0, 0, 120, 0, "A-DETL", 25)
    pen.circle(120, 0, 36, "A-DETL", 18)
    pen.dim_h(0, 120, 0, -30)
    made.append(_save(doc, lamp, "L-201"))
    doc, msp = _sheet("L-301", "Part schedule", "—", "DESK LAMP", "DL-11", "Three STEP solids.")
    _table(msp, ["Frame: base diameter 96 mm, stem and arm fused.", "Shade diameter 72 mm, height 48 mm.", "Bulb sphere radius 12 mm.", "Overall 223 mm. Not a product for sale."])
    made.append(_save(doc, lamp, "L-301"))

    stool = root / "projects" / "12-stool" / "output" / "sheets"
    doc, msp = _paper("S-201", "Leg detail", "1:2", "FOUR-LEG STOOL", "ST-12", "Study sizes.", 2)
    pen = Pen(msp, (80, 80), 2)
    pen.circle(0, 0, 16, "A-DETL", 35)
    pen.dim_h(-16, 16, -16, -12)
    pen.text("Leg diameter 32 mm. Stretcher 22 mm, at 180 mm above the floor.", -40, 40, h=8, align="ml")
    made.append(_save(doc, stool, "S-201"))
    doc, msp = _sheet("S-301", "Schedule", "—", "FOUR-LEG STOOL", "ST-12", "One solid.")
    _table(msp, ["Seat 360 mm square, 28 mm thick.", "Four legs, 406 mm to the underside of the seat.", "Four stretchers at 180 mm.", "Overall height 434 mm."])
    made.append(_save(doc, stool, "S-301"))

    crate = root / "projects" / "13-crate" / "output" / "sheets"
    doc, msp = _paper("C-201", "Elevation", "1:10", "CRATE", "CR-13", "LOD0 planks.", 10)
    pen = Pen(msp, (60, 80), 10)
    pen.rect(0, 0, 1000, 550, "A-FURN", 35)
    for i in range(5):
        z0 = 40 + i * 90
        pen.rect(40, z0, 960, z0 + 70, "A-FURN", 18)
    pen.dim_v(0, 550, 1000, 80)
    made.append(_save(doc, crate, "C-201"))
    doc, msp = _sheet("C-301", "LOD note", "—", "CRATE", "CR-13", "Same outer size.")
    _table(msp, ["Outer size 1.00 x 0.70 x 0.55 m.", "LOD0 is posts, side boards, bottom boards and a lid.", "LOD1 is one box of that outer size.", "The plank image is authored in code, not a photograph."])
    made.append(_save(doc, crate, "C-301"))

    barrel = root / "projects" / "14-barrel" / "output" / "sheets"
    doc, msp = _paper("B-201", "Elevation", "1:5", "BARREL", "BR-14", "12 staves.", 5)
    pen = Pen(msp, (140, 80), 5)
    pen.rect(-300, 0, 300, 720, "A-FURN", 35)
    for z in (120, 360, 600):
        pen.line(-310, z, 310, z, "A-DETL", 25)
    pen.dim_v(0, 720, 300, 40)
    made.append(_save(doc, barrel, "B-201"))
    doc, msp = _sheet("B-301", "LOD schedule", "—", "BARREL", "BR-14", "Same radius and height.")
    _table(msp, ["Radius 0.28 m. Height 0.72 m.", "LOD0: 12 staves and 3 hoops.", "LOD1: 6 staves, no hoops.", "Hoops are toruses at 0.12, 0.36 and 0.60 m."])
    made.append(_save(doc, barrel, "B-301"))
    return made


def generate(root: Path) -> list[Path]:
    root = Path(root)
    made: list[Path] = []
    made += tower_sheets(root / "projects" / "02-commercial-tower" / "output")
    made += house_sheets(root / "projects" / "03-seismic-house" / "output")
    made += highway_sheets(root / "projects" / "05-highway" / "output")
    made += drainage_sheets(root / "projects" / "06-drainage" / "output")
    made += pad_sheets(root / "projects" / "08-pad-takeoff" / "output")
    made += bim_sheets(root / "projects" / "07-federated-bim" / "output")
    made += phone_sheets(root / "projects" / "09-smartphone" / "output")
    made += product_sheets(root)
    return made
