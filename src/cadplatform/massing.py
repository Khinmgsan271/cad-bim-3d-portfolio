"""Simple solid massing of Lantern Court House, from the drawing model.

Boxes follow the same wall, slab, column and stair coordinates as the DXF.
Openings are the gaps already left in the wall pieces, with a glass box in each.
This is a massing model, not a rendered visualisation and not an IFC.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh

from cadplatform.study_house import (
    COL,
    D,
    FOOT_BOT,
    STAIR_Y0,
    STAIR_Y1,
    W,
    columns,
    openings,
    slabs,
    solid_pieces,
    stair_treads,
    walls,
)

_M = 0.001  # millimetres to metres


def _box(x0, y0, z0, x1, y1, z1, rgb) -> trimesh.Trimesh:
    extents = (abs(x1 - x0) * _M, abs(y1 - y0) * _M, abs(z1 - z0) * _M)
    if min(extents) < 1e-4:
        return None
    mesh = trimesh.creation.box(extents=extents)
    mesh.apply_translation(
        ((x0 + x1) / 2 * _M, (y0 + y1) / 2 * _M, (z0 + z1) / 2 * _M)
    )
    color = np.tile(np.array(rgb + (255,), dtype=np.uint8), (len(mesh.vertices), 1))
    mesh.visual.vertex_colors = color
    return mesh


def _cut_rect(rect, hole):
    x0, y0, x1, y1 = rect
    hx0, hy0, hx1, hy1 = hole
    ax, ay = max(x0, hx0), max(y0, hy0)
    bx, by = min(x1, hx1), min(y1, hy1)
    if ax >= bx - 1 or ay >= by - 1:
        return [rect]
    parts = []
    if ay > y0 + 1:
        parts.append((x0, y0, x1, ay))
    if by < y1 - 1:
        parts.append((x0, by, x1, y1))
    if ax > x0 + 1:
        parts.append((x0, ay, ax, by))
    if bx < x1 - 1:
        parts.append((bx, ay, x1, by))
    return [p for p in parts if p[2] - p[0] > 1 and p[3] - p[1] > 1]


def _subtract(outer, holes) -> list[tuple[float, float, float, float]]:
    rects = [outer]
    for hole in holes:
        nxt = []
        for rect in rects:
            nxt.extend(_cut_rect(rect, hole))
        rects = nxt
    return rects


def build_meshes() -> list[trimesh.Trimesh]:
    meshes = []
    wall_rgb = {
        "external": (232, 226, 214),
        "internal": (196, 188, 176),
        "partition": (186, 178, 166),
        "parapet": (210, 204, 194),
        "upstand": (210, 204, 194),
        "railing": (70, 74, 78),
    }
    holes = openings()
    for wall in walls():
        rgb = wall_rgb.get(wall.kind, (220, 214, 204))
        for x0, y0, x1, y1 in solid_pieces(wall, holes):
            mesh = _box(x0, y0, wall.z0, x1, y1, wall.z1, rgb)
            if mesh is not None:
                meshes.append(mesh)
        if wall.kind in {"external", "internal"}:
            for opening in holes:
                if opening.wall_id != wall.id or opening.kind == "door":
                    continue
                mesh = _box(
                    opening.x0,
                    opening.y0,
                    opening.sill_z,
                    opening.x1,
                    opening.y1,
                    opening.head,
                    (150, 186, 198),
                )
                if mesh is not None:
                    meshes.append(mesh)

    for column in columns():
        mesh = _box(
            column.cx - COL / 2,
            column.cy - COL / 2,
            column.z0,
            column.cx + COL / 2,
            column.cy + COL / 2,
            column.z1,
            (120, 118, 112),
        )
        if mesh is not None:
            meshes.append(mesh)

    for slab in slabs():
        outer = (
            min(p[0] for p in slab.outer),
            min(p[1] for p in slab.outer),
            max(p[0] for p in slab.outer),
            max(p[1] for p in slab.outer),
        )
        holes_xy = [
            (
                min(p[0] for p in hole),
                min(p[1] for p in hole),
                max(p[0] for p in hole),
                max(p[1] for p in hole),
            )
            for hole in slab.holes
        ]
        for x0, y0, x1, y1 in _subtract(outer, holes_xy):
            mesh = _box(x0, y0, slab.z0, x1, y1, slab.z1, (168, 164, 156))
            if mesh is not None:
                meshes.append(mesh)

    for x0, x1, z0, z1 in stair_treads():
        mesh = _box(x0, STAIR_Y0, z0, x1, STAIR_Y1, z1, (150, 146, 138))
        if mesh is not None:
            meshes.append(mesh)

    # A thin ground plate so the massing sits on something. Not a site survey.
    pad = _box(-2000, -3000, FOOT_BOT - 40, W + 2000, D + 2000, FOOT_BOT, (196, 190, 176))
    if pad is not None:
        meshes.append(pad)
    return meshes


def write_massing(path: Path) -> dict:
    meshes = [m for m in build_meshes() if m is not None]
    combined = trimesh.util.concatenate(meshes)
    # glTF is Y-up. Rotate the Z-up building so floor-to-roof is Y.
    combined.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    path.parent.mkdir(parents=True, exist_ok=True)
    combined.export(path)
    loaded = trimesh.load(path, force="mesh")
    bounds = loaded.bounds
    size = bounds[1] - bounds[0]
    return {
        "triangles": int(len(loaded.faces)),
        "vertices": int(len(loaded.vertices)),
        "size_m": [round(float(v), 3) for v in size],
        "watertight": bool(loaded.is_watertight),
    }


