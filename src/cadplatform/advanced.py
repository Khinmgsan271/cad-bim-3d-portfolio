"""Projects 10–14 brought up from single solids toward a reviewable study.

Each drawing is dimensioned from the same sizes as the mesh. Nothing here is
a product for sale or a room that was built.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

from cadplatform.dxfutil import Pen, audit, draw_titleblock, export_plots, new_doc

NOTE = "Concept study. Educational, not stamped engineering, not for construction."


def _save(doc, folder: Path, stem: str) -> None:
    errors = audit(doc)
    if errors:
        raise RuntimeError(f"{stem} {errors[:2]}")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / stem
    doc.saveas(path.with_suffix(".dxf"))
    export_plots(doc, path, png=True)


def _sheet(number, title, scale, project, study_id, dimlfac):
    doc = new_doc(dimlfac, dimlfac)
    msp = doc.modelspace()
    draw_titleblock(msp, number, title, scale, project=project, study_id=study_id, subtitle=NOTE)
    return doc, msp


def _yup(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    mesh.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    return mesh


def _box(x0, y0, z0, x1, y1, z1):
    extents = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    if min(extents) < 1e-9:
        return None
    mesh = trimesh.creation.box(extents=extents)
    mesh.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return mesh


def _cad_mesh(solid: cq.Workplane, shift=(0.0, 0.0, 0.0)) -> trimesh.Trimesh:
    verts, faces = solid.val().tessellate(0.3)
    points = np.array([(v.x, v.y, v.z) for v in verts], dtype=float)
    mesh = trimesh.Trimesh(points, np.array(faces), process=False)
    mesh.apply_translation(np.array(shift, dtype=float))
    mesh.apply_scale(0.001)
    return _yup(mesh)


def _wood_image() -> np.ndarray:
    image = np.zeros((64, 128, 3), dtype=np.uint8)
    image[:, :] = (168, 118, 72)
    for row in range(0, 64, 8):
        image[row : row + 2, :] = (96, 62, 34)
    return image


def _unwrap(mesh: trimesh.Trimesh, image: np.ndarray) -> trimesh.Trimesh:
    """One UV square per triangle. Enough for a crate plank, not a sculpt."""
    new_v, new_f, new_uv = [], [], []
    for face in mesh.faces:
        base = len(new_v)
        for index, vi in enumerate(face):
            new_v.append(mesh.vertices[vi])
            new_uv.append(((0, 0), (1, 0), (1, 1))[index])
        new_f.append([base, base + 1, base + 2])
    unwrapped = trimesh.Trimesh(new_v, new_f, process=False)
    unwrapped.visual = trimesh.visual.TextureVisuals(uv=np.array(new_uv, dtype=float), image=image)
    return unwrapped


# --- 10 reading room ---------------------------------------------------------

ROOM = {
    "width": 5400.0,
    "depth": 4200.0,
    "height": 2800.0,
    "wall": 200.0,
    "window": (1600.0, 3400.0, 900.0, 2200.0),
    "sofa": (700.0, 2500.0, 2800.0, 3400.0, 780.0),
    "table": (1700.0, 900.0, 3100.0, 1900.0, 450.0),
    "shelf": (3600.0, 400.0, 5100.0, 800.0, 1800.0),
    "rug": (800.0, 1100.0, 3000.0, 2400.0),
}


def _room_meshes() -> dict[str, list]:
    w, d, h, t = ROOM["width"], ROOM["depth"], ROOM["height"], ROOM["wall"]
    x0, x1, z0, z1 = ROOM["window"]
    parts: dict[str, list] = {
        "plaster": [
            _box(0, 0, 0, w, t, h),
            _box(0, d - t, 0, w, d, h),
            _box(0, 0, 0, t, d, h),
            _box(w - t, 0, 0, w, d, h),
            _box(0, 0, h - 120, w, d, h),
            # Wall below and beside the window, so the opening is a real hole.
            _box(t, 0, 0, x0, t, h),
            _box(x1, 0, 0, w - t, t, h),
            _box(x0, 0, 0, x1, t, z0),
            _box(x0, 0, z1, x1, t, h),
        ],
        "glass": [_box(x0, 20, z0, x1, 50, z1)],
        "frame": [
            _box(x0 - 40, 0, z0 - 40, x0, 70, z1 + 40),
            _box(x1, 0, z0 - 40, x1 + 40, 70, z1 + 40),
            _box(x0, 0, z0 - 40, x1, 70, z0),
            _box(x0, 0, z1, x1, 70, z1 + 40),
        ],
        "floor": [_box(t, t, 0, w - t, d - t, 18)],
        "upholstery": [_box(ROOM["sofa"][0], ROOM["sofa"][1], 0, ROOM["sofa"][2], ROOM["sofa"][3], ROOM["sofa"][4])],
        "furniture": [
            _box(ROOM["table"][0], ROOM["table"][1], 0, ROOM["table"][2], ROOM["table"][3], ROOM["table"][4]),
            _box(ROOM["shelf"][0], ROOM["shelf"][1], 0, ROOM["shelf"][2], ROOM["shelf"][3], ROOM["shelf"][4]),
        ],
        "rug": [_box(ROOM["rug"][0], ROOM["rug"][1], 18, ROOM["rug"][2], ROOM["rug"][3], 32)],
        "shade": [_box(2500, 1600, 2100, 2900, 2000, 2280)],
        "lamp": [_box(2680, 1780, 2280, 2720, 1820, h - 120)],
    }
    # The south wall was drawn as a full slab and then as pieces. Drop the full slab.
    parts["plaster"] = parts["plaster"][1:]
    return parts


def _room_sheets(folder: Path) -> None:
    w, d, h = ROOM["width"], ROOM["depth"], ROOM["height"]
    doc, msp = _sheet("R-101", "Floor plan", "1:50", "READING ROOM", "RR-10", 50)
    pen = Pen(msp, (40, 90), 50)
    pen.solid(0, 0, w, ROOM["wall"])
    pen.solid(0, d - ROOM["wall"], w, d)
    pen.solid(0, 0, ROOM["wall"], d)
    pen.solid(w - ROOM["wall"], 0, w, d)
    x0, x1, _, _ = ROOM["window"]
    pen.rect(x0, 0, x1, ROOM["wall"], "A-GLAZ", 18)
    pen.rect(*ROOM["sofa"][:4], "A-FURN", 18)
    pen.rect(*ROOM["table"][:4], "A-FURN", 18)
    pen.rect(*ROOM["shelf"][:4], "A-FURN", 18)
    pen.rect(*ROOM["rug"], "A-FLOR", 13)
    pen.dim_h(0, w, 0, -700)
    pen.dim_v(0, d, 0, -700)
    pen.text("Sofa 2.10 x 0.90", ROOM["sofa"][0] + 200, ROOM["sofa"][1] + 400, h=180)
    pen.text("Window 1.80", (x0 + x1) / 2, -200, h=180)
    _save(doc, folder, "R-101")

    doc, msp = _sheet("R-201", "South elevation", "1:50", "READING ROOM", "RR-10", 50)
    pen = Pen(msp, (50, 80), 50)
    pen.hatch_ansi(0, 0, w, h, scale=8)
    pen.rect(0, 0, w, h, "A-WALL", 50)
    pen.rect(x0, ROOM["window"][2], x1, ROOM["window"][3], "A-GLAZ", 25)
    pen.dim_h(x0, x1, ROOM["window"][2], -500)
    pen.dim_v(0, h, w, 600)
    pen.text("FFL 0.00", 200, 200, h=180)
    pen.text("Soffit 2.80", 200, h - 200, h=180)
    _save(doc, folder, "R-201")

    doc, msp = _sheet("R-301", "Section", "1:50", "READING ROOM", "RR-10", 50)
    pen = Pen(msp, (50, 80), 50)
    pen.hatch_ansi(0, 0, d, h, scale=8)
    pen.rect(0, 0, d, h, "A-WALL", 50)
    pen.rect(ROOM["sofa"][1], 0, ROOM["sofa"][3], ROOM["sofa"][4], "A-FURN", 18)
    pen.dim_v(0, h, d, 600)
    pen.dim_h(0, d, 0, -500)
    pen.text("Looking west. Sofa cut.", 400, h - 300, h=180, align="ml")
    _save(doc, folder, "R-301")


def generate_room(folder: Path) -> dict:
    folder = Path(folder)
    _room_sheets(folder / "sheets")
    scene = trimesh.Scene()
    for name, meshes in _room_meshes().items():
        mesh = trimesh.util.concatenate([item for item in meshes if item is not None])
        mesh.apply_scale(0.001)
        scene.add_geometry(_yup(mesh), geom_name=name, node_name=name)
    scene.export(folder / "ReadingRoom.glb")
    facts = {
        "width_m": 5.4,
        "depth_m": 4.2,
        "height_m": 2.8,
        "area_m2": round(5.4 * 4.2, 2),
        "sheets": ["R-101", "R-201", "R-301"],
        "furniture": ["sofa 2.10 x 0.90 x 0.78 m", "table 1.40 x 1.00 x 0.45 m", "shelf 1.50 x 0.40 x 1.80 m"],
        "assumptions": [NOTE, "Walls are 200 mm boxes. The window is a hole in the south wall."],
    }
    (folder / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


# --- 11 lamp and 12 stool ----------------------------------------------------

def _assembly(folder: Path, name: str, parts: list[tuple[str, cq.Workplane, tuple]]) -> dict:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    assembly = cq.Assembly(name=name)
    scene = trimesh.Scene()
    exploded = trimesh.Scene()
    for part_name, solid, shift in parts:
        assembly.add(solid, name=part_name)
        scene.add_geometry(_cad_mesh(solid), geom_name=part_name, node_name=part_name)
        exploded.add_geometry(_cad_mesh(solid, shift), geom_name=part_name, node_name=part_name)
    assembly.save(str(folder / f"{name}.step"), exportType="STEP")
    compound = assembly.toCompound()
    cq.exporters.export(compound, str(folder / f"{name}.stl"), tolerance=0.1, angularTolerance=0.2)
    scene.export(folder / f"{name}.glb")
    exploded.export(folder / f"{name}-exploded.glb")
    imported = cq.importers.importStep(str(folder / f"{name}.step"))
    return {
        "step_solids": int(imported.solids().size()),
        "volume_mm3": round(float(sum(s.Volume() for s in imported.solids().vals())), 1),
        "parts": [part_name for part_name, _, _ in parts],
    }


def generate_lamp(folder: Path) -> dict:
    base = cq.Workplane("XY").circle(48).extrude(10)
    stem = cq.Workplane("XY").circle(7).extrude(200).translate((0, 0, 10))
    arm = cq.Workplane("XY").box(130, 12, 10).translate((70, 0, 200))
    shade = cq.Workplane("XY").circle(36).extrude(48).translate((120, 0, 175))
    bulb = cq.Workplane("XY").sphere(12).translate((120, 0, 190))
    facts = _assembly(
        folder,
        "DeskLamp",
        [
            ("frame", base.union(stem).union(arm), (0, 0, 0)),
            ("shade", shade, (0, 0, 80)),
            ("glass", bulb, (0, 0, 40)),
        ],
    )
    doc, msp = _sheet("L-101", "Lamp elevation", "1:2", "DESK LAMP", "DL-11", 2)
    pen = Pen(msp, (80, 90), 2)
    pen.rect(-48, 0, 48, 10, "A-DETL", 35)
    pen.rect(-7, 10, 7, 210, "A-DETL", 25)
    pen.rect(5, 195, 135, 205, "A-DETL", 25)
    pen.rect(84, 175, 156, 223, "A-DETL", 18)
    pen.dim_v(0, 223, -48, -40)
    pen.dim_h(-48, 156, 0, -30)
    pen.text("Base Ø 96. Shade Ø 72. Overall 223 mm.", -40, 260, h=16, align="ml")
    _save(doc, folder / "sheets", "L-101")
    facts.update({"overall_mm": 223, "sheets": ["L-101"], "assumptions": ["Fused arm, stem and base. Shade and bulb are separate solids.", NOTE]})
    (Path(folder) / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


def generate_stool(folder: Path) -> dict:
    seat = cq.Workplane("XY").box(360, 360, 28).translate((0, 0, 406))
    wood = seat
    for x in (-145, 145):
        for y in (-145, 145):
            wood = wood.union(cq.Workplane("XY").center(x, y).circle(16).extrude(406))
    wood = wood.union(cq.Workplane("XY").box(290, 22, 22).translate((0, -145, 180)))
    wood = wood.union(cq.Workplane("XY").box(290, 22, 22).translate((0, 145, 180)))
    wood = wood.union(cq.Workplane("XY").box(22, 290, 22).translate((-145, 0, 180)))
    wood = wood.union(cq.Workplane("XY").box(22, 290, 22).translate((145, 0, 180)))
    facts = _assembly(folder, "FourLegStool", [("furniture", wood, (0, 0, 0))])
    doc, msp = _sheet("S-101", "Stool plan and elevation", "1:5", "FOUR-LEG STOOL", "ST-12", 5)
    plan = Pen(msp, (40, 150), 5)
    plan.rect(-180, -180, 180, 180, "A-FURN", 35)
    for x in (-145, 145):
        for y in (-145, 145):
            plan.circle(x, y, 16, "A-FURN", 18)
    plan.dim_h(-180, 180, -180, -25)
    elev = Pen(msp, (200, 70), 5)
    elev.rect(-180, 406, 180, 434, "A-FURN", 35)
    elev.rect(-161, 0, -129, 406, "A-FURN", 18)
    elev.rect(129, 0, 161, 406, "A-FURN", 18)
    elev.rect(-161, 169, 161, 191, "A-FURN", 18)
    elev.dim_v(0, 434, 180, 25)
    plan.text("Seat 360 mm. Legs Ø 32. Stretchers at 180 mm.", -180, 250, h=40, align="ml")
    _save(doc, folder / "sheets", "S-101")
    facts.update({"seat_mm": 360, "height_mm": 434, "sheets": ["S-101"], "assumptions": [NOTE]})
    (Path(folder) / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


# --- 13 crate and 14 barrel --------------------------------------------------

def _plank_crate() -> trimesh.Trimesh:
    image = _wood_image()
    planks = []
    # Corner posts, 0.04 m square, 0.50 m tall, inside a 1.00 x 0.70 footprint.
    for x in (0.0, 0.96):
        for y in (0.0, 0.66):
            planks.append(_box(x, y, 0.02, x + 0.04, y + 0.04, 0.52))
    # Five side boards on each long face, and four on each short face.
    for i in range(5):
        z0 = 0.04 + i * 0.09
        planks.append(_box(0.04, 0.0, z0, 0.96, 0.018, z0 + 0.07))
        planks.append(_box(0.04, 0.682, z0, 0.96, 0.70, z0 + 0.07))
    for i in range(4):
        z0 = 0.06 + i * 0.11
        planks.append(_box(0.0, 0.04, z0, 0.018, 0.66, z0 + 0.08))
        planks.append(_box(0.982, 0.04, z0, 1.0, 0.66, z0 + 0.08))
    for i, x0 in enumerate((0.08, 0.38, 0.68)):
        planks.append(_box(x0, 0.04, 0.0, x0 + 0.24, 0.66, 0.02))
    # Lid boards, sitting on the posts.
    for i, x0 in enumerate((0.06, 0.36, 0.66)):
        planks.append(_box(x0, 0.02, 0.52, x0 + 0.26, 0.68, 0.55))
    mesh = trimesh.util.concatenate(planks)
    return _yup(_unwrap(mesh, image))


def generate_crate(folder: Path) -> dict:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    detailed = _plank_crate()
    simple = _yup(_unwrap(trimesh.creation.box(extents=(1.0, 0.7, 0.55)), _wood_image()))
    detailed.export(folder / "Crate.glb")
    simple.export(folder / "Crate-lod1.glb")
    doc, msp = _sheet("C-101", "Crate sizes", "1:10", "CRATE", "CR-13", 10)
    pen = Pen(msp, (70, 90), 10)
    pen.rect(0, 0, 1000, 700, "A-FURN", 35)
    pen.dim_h(0, 1000, 0, -80)
    pen.dim_v(0, 700, 0, -80)
    pen.text("LOD0 is planks, posts and a lid. LOD1 is one box of the same outer size.", 0, 860, h=70, align="ml")
    pen.text(f"LOD0 triangles {len(detailed.faces)}. LOD1 triangles {len(simple.faces)}.", 0, 760, h=70, align="ml")
    _save(doc, folder / "sheets", "C-101")
    facts = {
        "size_m": [1.0, 0.7, 0.55],
        "lod_faces": {"Crate": int(len(detailed.faces)), "Crate-lod1": int(len(simple.faces))},
        "uv": "one square per triangle, authored plank image",
        "sheets": ["C-101"],
        "assumptions": [NOTE],
    }
    (folder / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


def _barrel(staves: int, hoops: bool) -> trimesh.Scene:
    scene = trimesh.Scene()
    radius, height = 0.28, 0.72
    stave_meshes = []
    for index in range(staves):
        angle = 2 * math.pi * index / staves
        mesh = trimesh.creation.box(extents=(0.12, 0.02, height))
        mesh.apply_transform(trimesh.transformations.rotation_matrix(angle, [0, 0, 1]))
        mesh.apply_translation((math.cos(angle) * radius, math.sin(angle) * radius, height / 2))
        stave_meshes.append(mesh)
    wood = _yup(trimesh.util.concatenate(stave_meshes))
    scene.add_geometry(wood, geom_name="furniture", node_name="furniture")
    if hoops:
        rings = []
        for z in (0.12, 0.36, 0.60):
            ring = trimesh.creation.torus(major_radius=radius + 0.02, minor_radius=0.012, major_sections=20, minor_sections=6)
            ring.apply_translation((0, 0, z))
            rings.append(ring)
        scene.add_geometry(_yup(trimesh.util.concatenate(rings)), geom_name="frame", node_name="frame")
    return scene


def generate_barrel(folder: Path) -> dict:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    detailed = _barrel(12, hoops=True)
    # LOD1 is the staves only, at half the count, and no hoops.
    simple = _barrel(6, hoops=False)
    detailed.export(folder / "Barrel-lod0.glb")
    simple.export(folder / "Barrel-lod1.glb")
    faces = {
        "Barrel-lod0": int(sum(len(g.faces) for g in detailed.geometry.values())),
        "Barrel-lod1": int(sum(len(g.faces) for g in simple.geometry.values())),
    }
    doc, msp = _sheet("B-101", "Barrel", "1:5", "BARREL", "BR-14", 5)
    pen = Pen(msp, (120, 100), 5)
    pen.circle(0, 360, 280, "A-FURN", 35)
    pen.circle(0, 360, 300, "A-DETL", 18)
    pen.dim_h(-280, 280, 0, -40)
    pen.text("12 staves, 3 hoops. LOD1 drops the hoops and keeps 6 staves.", -280, 780, h=40, align="ml")
    pen.text(f"LOD0 faces {faces['Barrel-lod0']}. LOD1 faces {faces['Barrel-lod1']}.", -280, 700, h=40, align="ml")
    _save(doc, folder / "sheets", "B-101")
    facts = {"lod_faces": faces, "radius_m": 0.28, "height_m": 0.72, "staves_lod0": 12, "hoops": 3, "sheets": ["B-101"], "assumptions": [NOTE]}
    (folder / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts
