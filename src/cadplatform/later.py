"""Study 08, the pad takeoff. Projects 10–14 are built in advanced.py."""

from __future__ import annotations

import json
import math
from pathlib import Path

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


def generate_later(root: Path) -> dict:
    from cadplatform.advanced import generate_barrel, generate_crate, generate_lamp, generate_room, generate_stool

    root = Path(root)
    return {
        "08": generate_pad(root / "projects" / "08-pad-takeoff" / "output"),
        "10": generate_room(root / "projects" / "10-reading-room" / "output"),
        "11": generate_lamp(root / "projects" / "11-desk-lamp" / "output"),
        "12": generate_stool(root / "projects" / "12-stool" / "output"),
        "13": generate_crate(root / "projects" / "13-crate" / "output"),
        "14": generate_barrel(root / "projects" / "14-barrel" / "output"),
    }
