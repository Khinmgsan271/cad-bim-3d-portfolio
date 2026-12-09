"""Studies 08 and 10–14. Every number is computed here. Not for construction."""

from __future__ import annotations

import json
import math
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh
from ezdxf.enums import TextEntityAlignment

from cadplatform.dxfutil import audit, draw_titleblock, export_plots, new_doc

NOTE = "Concept study. Educational, not stamped engineering, not for construction."


def _sheet(number, title, scale, project, study_id):
    doc = new_doc(100, 50)
    msp = doc.modelspace()
    draw_titleblock(msp, number, title, scale, project=project, study_id=study_id, subtitle=NOTE)
    return doc, msp


def _text(msp, text, x, y, h=2.4, bold=False):
    ent = msp.add_text(text, dxfattribs={"layer": "A-ANNO", "style": "BODB" if bold else "BODY", "height": h})
    ent.set_placement((x, y), align=TextEntityAlignment.LEFT)


def _save(doc, folder: Path, stem: str) -> None:
    errors = audit(doc)
    if errors:
        raise RuntimeError(f"{stem} {errors[:2]}")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / stem
    doc.saveas(path.with_suffix(".dxf"))
    export_plots(doc, path, png=True)


def _yup(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    mesh.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    return mesh


def _box(x0, y0, z0, x1, y1, z1):
    extents = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    if min(extents) < 1e-6:
        return None
    mesh = trimesh.creation.box(extents=extents)
    mesh.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return mesh


# --- 08 pad takeoff ----------------------------------------------------------

def pad_takeoff(cell: float = 2.0) -> dict:
    """Existing ground is a function. The pad is a level 0.55 m platform."""
    nx, ny = 12, 8
    cut = fill = 0.0
    cells = []
    for i in range(nx):
        for j in range(ny):
            x = (i + 0.5) * cell
            y = (j + 0.5) * cell
            existing = 0.35 * math.sin(x / 4.0) + 0.02 * y
            on_pad = 4.0 <= x <= 16.0 and 2.0 <= y <= 12.0
            proposed = 0.55 if on_pad else existing
            depth = proposed - existing
            volume = depth * cell * cell
            if volume >= 0:
                fill += volume
            else:
                cut += -volume
            cells.append({"x": x, "y": y, "existing": round(existing, 3), "proposed": round(proposed, 3), "depth": round(depth, 3)})
    return {
        "cell_m": cell,
        "cells": nx * ny,
        "pad_m": [12.0, 10.0],
        "pad_level_m": 0.55,
        "cut_m3": round(cut, 2),
        "fill_m3": round(fill, 2),
        "net_m3": round(fill - cut, 2),
        "sample": cells[0],
        "assumptions": [
            "Existing ground is 0.35 sin(x/4) + 0.02 y. Not a survey.",
            "Proposed pad is level at 0.55 m over x 4–16 m and y 2–12 m.",
            "Volume is depth times the 2 m cell. No bulking factor.",
            NOTE,
        ],
    }


def generate_pad(folder: Path) -> dict:
    folder = Path(folder)
    facts = pad_takeoff()
    doc, msp = _sheet("Q-101", "Pad plan", "1:200", "PAD TAKEOFF", "PD-08")
    _text(msp, f"Cut {facts['cut_m3']} m3   Fill {facts['fill_m3']} m3   Net {facts['net_m3']} m3", 20, 250, 3.2, True)
    _text(msp, "2 m cells. Pad 12 m by 10 m at 0.55 m. Ground is a function.", 20, 242, 2.2)
    msp.add_lwpolyline([(40, 80), (160, 80), (160, 160), (40, 160)], close=True, dxfattribs={"layer": "A-SITE", "lineweight": 50})
    _save(doc, folder / "sheets", "Q-101")
    # Two surfaces in metres, then Y-up for glTF.
    def surface(proposed: bool):
        xs = np.linspace(0, 24, 13)
        ys = np.linspace(0, 16, 9)
        verts = []
        for y in ys:
            for x in xs:
                existing = 0.35 * math.sin(x / 4.0) + 0.02 * y
                z = 0.55 if proposed and 4 <= x <= 16 and 2 <= y <= 12 else existing
                verts.append((x, y, z))
        verts = np.array(verts)
        faces = []
        for j in range(8):
            for i in range(12):
                a = j * 13 + i
                faces += [[a, a + 1, a + 14], [a, a + 14, a + 13]]
        return trimesh.Trimesh(verts, faces, process=False)

    scene = trimesh.Scene()
    for name, proposed in (("existing", False), ("proposed", True)):
        mesh = _yup(surface(proposed))
        scene.add_geometry(mesh, geom_name=name, node_name=name)
    scene.export(folder / "PadTakeoff.glb")
    (folder / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


# --- 10 reading room ---------------------------------------------------------

def generate_room(folder: Path) -> dict:
    folder = Path(folder)
    # Millimetres. One room, one window, sofa and table from stated sizes.
    w, d, h = 5400.0, 4200.0, 2800.0
    doc, msp = _sheet("R-101", "Room plan", "1:50", "READING ROOM", "RR-10")
    msp.add_lwpolyline([(40, 80), (148, 80), (148, 164), (40, 164)], close=True, dxfattribs={"layer": "A-WALL", "lineweight": 50})
    _text(msp, "5.40 m x 4.20 m x 2.80 m. Window 1.80 m. Sofa 2.00 x 0.85 m.", 20, 250, 2.6, True)
    _save(doc, folder / "sheets", "R-101")
    parts = {
        "plaster": [
            _box(0, 0, 0, w, 200, h),
            _box(0, d - 200, 0, w, d, h),
            _box(0, 0, 0, 200, d, h),
            _box(w - 200, 0, 0, w, d, h),
            _box(0, 0, h - 150, w, d, h),
        ],
        "glass": [_box(1600, 0, 800, 3400, 80, 2400)],
        "floor": [_box(200, 200, 0, w - 200, d - 200, 18)],
        "upholstery": [_box(600, 2600, 0, 2600, 3450, 750)],
        "furniture": [_box(1800, 1200, 0, 3200, 2000, 450)],
    }
    scene = trimesh.Scene()
    for name, meshes in parts.items():
        mesh = trimesh.util.concatenate([m for m in meshes if m])
        mesh.apply_scale(0.001)
        scene.add_geometry(_yup(mesh), geom_name=name, node_name=name)
    scene.export(folder / "ReadingRoom.glb")
    facts = {"width_m": 5.4, "depth_m": 4.2, "height_m": 2.8, "area_m2": round(5.4 * 4.2, 2), "assumptions": [NOTE]}
    (folder / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


def _export_solid(folder: Path, name: str, solid: cq.Workplane) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(solid, str(folder / f"{name}.step"))
    cq.exporters.export(solid, str(folder / f"{name}.stl"))
    mesh = solid.val().tessellate(0.2)
    verts = np.array([(v.x, v.y, v.z) for v in mesh[0]], dtype=float)
    tri = trimesh.Trimesh(verts, np.array(mesh[1]))
    tri.apply_scale(0.001)
    _yup(tri).export(folder / f"{name}.glb")
    return {"triangles": int(len(tri.faces)), "volume_mm3": round(float(solid.val().Volume()), 1)}


def generate_lamp(folder: Path) -> dict:
    """Desk lamp in millimetres. Base, stem, arm, shade. Original, not a product copy."""
    base = cq.Workplane("XY").circle(45).extrude(8)
    stem = cq.Workplane("XY").circle(7).extrude(220)
    arm = cq.Workplane("XY").center(50, 0).transformed(offset=(0, 0, 220)).box(110, 12, 8)
    shade = cq.Workplane("XY").center(95, 0).transformed(offset=(0, 0, 200)).circle(28).extrude(36)
    solid = base.union(stem).union(arm).union(shade)
    facts = _export_solid(Path(folder), "DeskLamp", solid)
    facts["parts"] = ["base", "stem", "arm", "shade"]
    facts["assumptions"] = ["One fused solid for the study file.", NOTE]
    (Path(folder) / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


def generate_stool(folder: Path) -> dict:
    seat = cq.Workplane("XY").box(360, 360, 28)
    legs = cq.Workplane("XY")
    for x in (-140, 140):
        for y in (-140, 140):
            legs = legs.union(cq.Workplane("XY").center(x, y).circle(14).extrude(-420))
    solid = seat.union(legs)
    facts = _export_solid(Path(folder), "FourLegStool", solid)
    facts["seat_mm"] = 360
    facts["height_mm"] = 448
    facts["assumptions"] = [NOTE]
    (Path(folder) / "summary.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


def generate_crate(folder: Path) -> dict:
    """1 m crate with a box UV layout. The texture is a flat colour chart, not a photo."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    mesh = trimesh.creation.box(extents=(1.0, 0.7, 0.55))
    uv = []
    for _ in range(len(mesh.vertices)):
        uv.append((0.0, 0.0))
    # Per-face UVs by rewriting as unmerged vertices.
    faces = mesh.faces
    verts = mesh.vertices
    new_v, new_f, new_uv = [], [], []
    for i, face in enumerate(faces):
        base = len(new_v)
        quad_uv = [(0, 0), (1, 0), (1, 1)]
        for k, vi in enumerate(face):
            new_v.append(verts[vi])
            new_uv.append(quad_uv[k])
        new_f.append([base, base + 1, base + 2])
    unwrapped = trimesh.Trimesh(new_v, new_f, process=False)
    image = np.zeros((64, 64, 3), dtype=np.uint8)
    image[:, :] = (176, 122, 74)
    image[::8, :] = (90, 60, 30)
    visual = trimesh.visual.TextureVisuals(uv=np.array(new_uv, dtype=float), image=image)
    unwrapped.visual = visual
    _yup(unwrapped).export(folder / "Crate.glb")
    (folder / "summary.json").write_text(json.dumps({"size_m": [1.0, 0.7, 0.55], "uv": "one uv triangle per face", "assumptions": [NOTE]}, indent=2) + "\n", encoding="utf-8")
    return {"size_m": [1.0, 0.7, 0.55]}


def generate_barrel(folder: Path) -> dict:
    """Two LODs of one barrel. Segment counts are the only difference."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    counts = {}
    for name, sections in (("Barrel-lod0", 16), ("Barrel-lod1", 6)):
        mesh = trimesh.creation.cylinder(radius=0.28, height=0.72, sections=sections)
        _yup(mesh).export(folder / f"{name}.glb")
        counts[name] = int(len(mesh.faces))
    (folder / "summary.json").write_text(json.dumps({"lod_faces": counts, "radius_m": 0.28, "height_m": 0.72, "assumptions": [NOTE]}, indent=2) + "\n", encoding="utf-8")
    return counts


def generate_later(root: Path) -> dict:
    root = Path(root)
    return {
        "08": generate_pad(root / "projects" / "08-pad-takeoff" / "output"),
        "10": generate_room(root / "projects" / "10-reading-room" / "output"),
        "11": generate_lamp(root / "projects" / "11-desk-lamp" / "output"),
        "12": generate_stool(root / "projects" / "12-stool" / "output"),
        "13": generate_crate(root / "projects" / "13-crate" / "output"),
        "14": generate_barrel(root / "projects" / "14-barrel" / "output"),
    }
