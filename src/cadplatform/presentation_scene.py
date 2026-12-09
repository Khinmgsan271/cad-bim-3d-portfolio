"""Named parts of Lantern Court House for the Cycles presentation renders.

Coordinates are the same millimetre model as the drawings. Furniture blocks are
the plan symbols extruded. Fins, the porch canopy and railing posts are added
on those coordinates. This is not a photograph and not a specification.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh

from cadplatform.study_house import (
    COURT,
    D,
    FFL_FF,
    GF_WALL_TOP,
    PARAPET_TOP,
    ROOF_TOS,
    STAIR_Y0,
    STAIR_Y1,
    W,
    columns,
    furniture,
    openings,
    rooms,
    slabs,
    solid_pieces,
    stair_treads,
    walls,
)

_M = 0.001


def _box(x0, y0, z0, x1, y1, z1) -> trimesh.Trimesh | None:
    extents = (abs(x1 - x0) * _M, abs(y1 - y0) * _M, abs(z1 - z0) * _M)
    if min(extents) < 1e-4:
        return None
    mesh = trimesh.creation.box(extents=extents)
    mesh.apply_translation(((x0 + x1) / 2 * _M, (y0 + y1) / 2 * _M, (z0 + z1) / 2 * _M))
    return mesh


def _add(parts: dict, name: str, mesh) -> None:
    if mesh is None:
        return
    parts.setdefault(name, []).append(mesh)


def _frames(parts, opening) -> None:
    """40 mm metal border around a window, in the wall thickness."""
    t = 40.0
    x0, y0, x1, y1 = opening.x0, opening.y0, opening.x1, opening.y1
    z0, z1 = opening.sill_z, opening.head
    if abs(x1 - x0) >= abs(y1 - y0):
        _add(parts, "frame", _box(x0, y0, z0, x1, y1, z0 + t))
        _add(parts, "frame", _box(x0, y0, z1 - t, x1, y1, z1))
        _add(parts, "frame", _box(x0, y0, z0, x0 + t, y1, z1))
        _add(parts, "frame", _box(x1 - t, y0, z0, x1, y1, z1))
    else:
        _add(parts, "frame", _box(x0, y0, z0, x1, y1, z0 + t))
        _add(parts, "frame", _box(x0, y0, z1 - t, x1, y1, z1))
        _add(parts, "frame", _box(x0, y0, z0, x1, y0 + t, z1))
        _add(parts, "frame", _box(x0, y1 - t, z0, x1, y1, z1))


def _fins(parts) -> None:
    """Vertical metal fins on the south face, skipped where a window sits."""
    south = [o for o in openings() if o.wall_id.startswith("GF-S-") or o.wall_id.startswith("FF-S-")]
    x = 400.0
    while x < W - 200:
        blocked = any(o.x0 - 80 <= x <= o.x1 + 80 for o in south)
        if not blocked:
            _add(parts, "fin", _box(x, -280, 400, x + 60, 40, 2800))
            _add(parts, "fin", _box(x, -280, FFL_FF + 400, x + 60, 40, FFL_FF + 2800))
        x += 900.0


def _rail_posts(parts, wall) -> None:
    span = max(wall.x1 - wall.x0, wall.y1 - wall.y0)
    count = max(2, int(span / 1200) + 1)
    for i in range(count):
        t = i / (count - 1)
        if wall.horizontal:
            x = wall.x0 + t * (wall.x1 - wall.x0)
            y = (wall.y0 + wall.y1) / 2
            _add(parts, "rail", _box(x - 20, y - 20, wall.z0, x + 20, y + 20, wall.z1))
        else:
            x = (wall.x0 + wall.x1) / 2
            y = wall.y0 + t * (wall.y1 - wall.y0)
            _add(parts, "rail", _box(x - 20, y - 20, wall.z0, x + 20, y + 20, wall.z1))
    _add(parts, "rail", _box(wall.x0, wall.y0, wall.z1 - 40, wall.x1, wall.y1, wall.z1))
    # Balcony edge is a glass balustrade between the posts, not a solid wall.
    if wall.id.startswith("FF-RAIL-B"):
        _add(parts, "glass", _box(wall.x0, wall.y0, wall.z0 + 80, wall.x1, wall.y1, wall.z1 - 50))


def _floors(parts) -> None:
    """A thin finish on each enclosed room so interiors are not bare concrete."""
    for room in rooms():
        if room.name in {"Open to below", "Courtyard void", "Courtyard"}:
            continue
        if "open" in room.ceiling:
            continue
        z0 = 0.0 if room.storey == "GF" else FFL_FF
        name = "floor" if "timber" in room.finish else "tile"
        _add(parts, name, _box(room.x0 + 30, room.y0 + 30, z0, room.x1 - 30, room.y1 - 30, z0 + 18))


def _overhang(parts) -> None:
    """400 mm roof overhang and a coping on the parapet. Same plan origin as the walls."""
    t = 120.0
    o = 400.0
    z1 = ROOF_TOS
    z0 = z1 - t
    _add(parts, "slab", _box(-o, -o, z0, W + o, 0, z1))
    _add(parts, "slab", _box(-o, D, z0, W + o, D + o, z1))
    _add(parts, "slab", _box(-o, 0, z0, 0, D, z1))
    _add(parts, "slab", _box(W, 0, z0, W + o, D, z1))
    cap = 150.0
    zc0, zc1 = PARAPET_TOP - 90, PARAPET_TOP
    _add(parts, "fin", _box(-cap, -cap, zc0, W + cap, cap, zc1))
    _add(parts, "fin", _box(-cap, D - cap, zc0, W + cap, D + cap, zc1))
    _add(parts, "fin", _box(-cap, cap, zc0, cap, D - cap, zc1))
    _add(parts, "fin", _box(W - cap, cap, zc0, W + cap, D - cap, zc1))


def _drive(parts) -> None:
    """Paved approach to the porch. Not a surveyed driveway."""
    _add(parts, "drive", _box(4000, -7500, -70, 11000, -150, -15))


def _furniture_mesh(item) -> trimesh.Trimesh | None:
    heights = {
        "Sofa": 750,
        "Table": 750,
        "Dining table": 760,
        "Counter": 900,
        "Bed": 550,
        "Desk": 750,
        "WC": 400,
        "Basin": 850,
    }
    z1 = heights.get(item["name"], 700)
    base = 0 if item["storey"] == "GF" else FFL_FF
    return _box(item["x0"], item["y0"], base, item["x1"], item["y1"], base + z1)


def build_parts() -> dict[str, list]:
    parts: dict[str, list] = {}
    holes = openings()
    for wall in walls():
        if wall.kind == "railing":
            _rail_posts(parts, wall)
            continue
        name = "plaster" if wall.kind == "external" else "partition"
        for x0, y0, x1, y1 in solid_pieces(wall, holes):
            _add(parts, name, _box(x0, y0, wall.z0, x1, y1, wall.z1))
        if wall.kind == "external":
            for opening in holes:
                if opening.wall_id != wall.id or opening.kind == "door":
                    continue
                _add(
                    parts,
                    "glass",
                    _box(opening.x0, opening.y0, opening.sill_z, opening.x1, opening.y1, opening.head),
                )
                _frames(parts, opening)
    for column in columns():
        _add(
            parts,
            "column",
            _box(column.cx - 150, column.cy - 150, column.z0, column.cx + 150, column.cy + 150, column.z1),
        )
    for slab in slabs():
        outer = (
            min(p[0] for p in slab.outer),
            min(p[1] for p in slab.outer),
            max(p[0] for p in slab.outer),
            max(p[1] for p in slab.outer),
        )
        holes_xy = [
            (min(p[0] for p in hole), min(p[1] for p in hole), max(p[0] for p in hole), max(p[1] for p in hole))
            for hole in slab.holes
        ]
        rects = [outer]
        for hole in holes_xy:
            nxt = []
            for rect in rects:
                nxt.extend(_cut(rect, hole))
            rects = nxt
        for x0, y0, x1, y1 in rects:
            _add(parts, "slab", _box(x0, y0, slab.z0, x1, y1, slab.z1))
    for x0, x1, z0, z1 in stair_treads():
        _add(parts, "stair", _box(x0, STAIR_Y0, z0, x1, STAIR_Y1, z1))
    for item in furniture():
        kind = "upholstery" if item["name"] == "Sofa" else "furniture"
        _add(parts, kind, _furniture_mesh(item))
    _floors(parts)
    _overhang(parts)
    _drive(parts)
    # Porch canopy under the balcony, on the coordinates already drawn on the plan.
    _add(parts, "canopy", _box(5600, -1600, GF_WALL_TOP - 120, 9800, 0, GF_WALL_TOP))
    for x in (5750, 9650):
        _add(parts, "canopy", _box(x, -1500, 0, x + 80, -1420, GF_WALL_TOP - 120))
    cx0, cy0, cx1, cy1 = COURT
    _add(parts, "paving", _box(cx0, cy0, -40, cx1, cy1, 10))
    _add(parts, "paving", _box(-2000, -3000, -80, W + 2000, D + 2000, -20))
    _fins(parts)
    return parts


def _cut(rect, hole):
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


def write_scene(path: Path) -> dict:
    parts = build_parts()
    scene = trimesh.Scene()
    counts = {}
    rotation = trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])
    for name, meshes in parts.items():
        combined = trimesh.util.concatenate(meshes)
        combined.apply_transform(rotation)
        scene.add_geometry(combined, geom_name=name, node_name=name)
        counts[name] = int(len(combined.vertices))
    path.parent.mkdir(parents=True, exist_ok=True)
    scene.export(path)
    return counts
