"""Kite S1 — an original parametric phone.

Dimensions are millimetres. The body is a CadQuery solid with filleted
corners, a screen pocket, a USB-C cut and side-button recesses. Glass,
camera island, lenses and buttons are separate parts so the STEP file
is an assembly.

Not a copy of a shipping phone, and not a manufactured prototype.
"""

from __future__ import annotations

import json
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

# Overall body.
W, H, T = 71.8, 156.2, 8.6
PLAN_R = 8.4
EDGE_R = 0.55
# Screen opening, slightly lower so the bottom bezel is larger.
SW, SH = 66.6, 147.2
SCREEN_DY = 0.6  # shift toward the top (+Y)
SCREEN_DEPTH = 0.7
# Camera island on the back, upper left. Not a centred bar.
CAM_W, CAM_H, CAM_T = 34.0, 18.0, 1.15
CAM_X, CAM_Y = -12.0, 58.0


def _rounded_box(w, h, t, radius):
    body = cq.Workplane("XY").box(w, h, t)
    return body.edges("|Z").fillet(radius)


def frame() -> cq.Workplane:
    body = _rounded_box(W, H, T, PLAN_R)
    body = body.edges(">Z or <Z").fillet(EDGE_R)
    screen = (
        cq.Workplane("XY")
        .workplane(offset=T / 2 - SCREEN_DEPTH)
        .center(0, SCREEN_DY)
        .rect(SW, SH)
        .extrude(SCREEN_DEPTH + 1)
        .edges("|Z")
        .fillet(6.5)
    )
    body = body.cut(screen)
    # USB-C, bottom edge, centred in the thickness.
    usb = cq.Workplane("XZ").center(0, -0.2).rect(9.0, 2.6).extrude(12, both=True)
    usb = usb.translate((0, -H / 2, 0))
    body = body.cut(usb)
    # Speaker slot.
    slot = cq.Workplane("XZ").center(16, -0.2).rect(12.0, 1.1).extrude(8, both=True)
    body = body.translate((0, 0, 0))
    body = body.cut(slot.translate((0, -H / 2, 0)))
    # Power button recess, right side.
    power = cq.Workplane("YZ").center(18, 0).rect(22, 2.2).extrude(3, both=True)
    body = body.cut(power.translate((W / 2, 0, 0)))
    # Volume recesses, left side.
    for dy in (8, -12):
        vol = cq.Workplane("YZ").center(dy, 0).rect(14, 2.0).extrude(3, both=True)
        body = body.cut(vol.translate((-W / 2, 0, 0)))
    return body


def display() -> cq.Workplane:
    glass = (
        cq.Workplane("XY")
        .box(SW - 0.6, SH - 0.6, 0.55)
        .edges("|Z")
        .fillet(6.0)
    )
    return glass.translate((0, SCREEN_DY, T / 2 - SCREEN_DEPTH + 0.28))


def back_panel() -> cq.Workplane:
    panel = cq.Workplane("XY").box(W - 3.2, H - 3.2, 0.6).edges("|Z").fillet(7.0)
    return panel.translate((0, 0, -T / 2 + 0.45))


def camera_island() -> cq.Workplane:
    island = cq.Workplane("XY").box(CAM_W, CAM_H, CAM_T).edges("|Z").fillet(3.2)
    return island.translate((CAM_X, CAM_Y, -T / 2 - CAM_T / 2 + 0.15))


def lens(dx, dy, diameter=10.4) -> cq.Workplane:
    glass = cq.Workplane("XY").circle(diameter / 2).extrude(0.35).edges(">Z").fillet(0.12)
    return glass.translate((CAM_X + dx, CAM_Y + dy, -T / 2 - CAM_T + 0.2))


def button(length, width, dy, side) -> cq.Workplane:
    btn = cq.Workplane("YZ").center(dy, 0).rect(length, width).extrude(0.7)
    x = (W / 2 - 0.15) if side > 0 else (-W / 2 - 0.55)
    return btn.translate((x, 0, 0))


def parts() -> list[tuple[str, cq.Workplane, tuple[int, int, int]]]:
    return [
        ("frame", frame(), (28, 28, 30)),
        ("display", display(), (150, 186, 198)),
        ("back", back_panel(), (18, 18, 20)),
        ("camera", camera_island(), (36, 36, 38)),
        ("lens-a", lens(-7, 0), (20, 24, 28)),
        ("lens-b", lens(7, 0, 8.2), (20, 24, 28)),
        ("power", button(20, 2.0, 18, 1), (70, 72, 76)),
        ("volume-up", button(12, 1.8, 8, -1), (70, 72, 76)),
        ("volume-down", button(12, 1.8, -12, -1), (70, 72, 76)),
    ]


def _mesh(part: cq.Workplane, rgb, explode=(0, 0, 0)) -> trimesh.Trimesh:
    solid = part.val()
    verts, faces = solid.tessellate(0.15)
    points = np.array([[v.x, v.y, v.z] for v in verts], dtype=float)
    mesh = trimesh.Trimesh(points, np.array(faces), process=False)
    mesh.apply_translation(np.array(explode, dtype=float))
    # CAD is Z-up millimetres. glTF is Y-up metres.
    mesh.apply_scale(0.001)
    mesh.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    color = np.tile(np.array(rgb + (255,), dtype=np.uint8), (len(mesh.vertices), 1))
    mesh.visual.vertex_colors = color
    return mesh


def _scene(exploded: bool) -> trimesh.Scene:
    scene = trimesh.Scene()
    offsets = {
        "display": (0, 0, 18),
        "back": (0, 0, -16),
        "camera": (0, 0, -28),
        "lens-a": (0, 0, -36),
        "lens-b": (0, 0, -36),
        "power": (22, 0, 0),
        "volume-up": (-22, 0, 0),
        "volume-down": (-22, 0, 0),
    }
    for name, part, rgb in parts():
        shift = offsets.get(name, (0, 0, 0)) if exploded else (0, 0, 0)
        scene.add_geometry(_mesh(part, rgb, shift), geom_name=name, node_name=name)
    return scene


def write_outputs(outdir: Path) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    assembly = cq.Assembly(name="Kite-S1")
    for name, part, rgb in parts():
        assembly.add(part, name=name, color=cq.Color(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, 1))
    step = outdir / "KiteS1.step"
    stl = outdir / "KiteS1.stl"
    assembly.save(str(step), exportType="STEP")
    cq.exporters.export(assembly.toCompound(), str(stl), tolerance=0.08, angularTolerance=0.2)
    _scene(False).export(outdir / "KiteS1.glb")
    _scene(True).export(outdir / "KiteS1-exploded.glb")
    # Orthographic drawings from the frame solid.
    frame().export(str(outdir / "KiteS1-front.svg"), opt={"projectionDir": (0, 0, 1), "width": 420, "height": 800, "showAxes": False})
    imported = cq.importers.importStep(str(step))
    volume = float(imported.val().Volume()) if imported.solids().size() == 1 else float(sum(s.Volume() for s in imported.solids().vals()))
    glb = trimesh.load(outdir / "KiteS1.glb")
    info = {
        "name": "Kite S1",
        "width_mm": W,
        "height_mm": H,
        "thickness_mm": T,
        "step_solids": int(imported.solids().size()),
        "step_volume_mm3": round(volume, 1),
        "glb_nodes": sorted(glb.graph.nodes_geometry) if hasattr(glb, "graph") else [],
        "note": "Original study model. Not a copy of a shipping phone and not a manufactured unit.",
    }
    (outdir / "phone.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info
