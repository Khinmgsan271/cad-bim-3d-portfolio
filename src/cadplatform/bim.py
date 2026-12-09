"""Federated IFC4 model of Lantern Court House.

Architecture, structure and MEP are separate files on one origin.
Quantities are stored on the elements and written to CSV.
Intersections are computed from the same axis-aligned solids written
into the IFC. IfcOpenShell 0.9.0.post1's BREP tree does not implement
clash_intersection_many, so that call is not used and not claimed.

Independent study. Not for construction.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.context
import ifcopenshell.api.feature
import ifcopenshell.api.geometry
import ifcopenshell.api.profile
import ifcopenshell.api.project
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.unit
import ifcopenshell.geom
import ifcopenshell.validate
import trimesh

from cadplatform.study_house import (
    BEAM_D,
    BEAM_W,
    COL,
    D,
    FOOT,
    FOOT_BOT,
    FOOT_TOP,
    W,
    beams,
    columns,
    ducts,
    footings,
    openings,
    pipes,
    quantity_summary,
    slabs,
    stair_treads,
    walls,
    STAIR_Y0,
    STAIR_Y1,
)

MM = 0.001


class Solid:
    def __init__(self, name, ifc_class, discipline, box, radius=0.0):
        self.name = name
        self.ifc_class = ifc_class
        self.discipline = discipline
        self.box = box  # metres, x0,y0,z0,x1,y1,z1
        self.radius = radius  # cylinder, if set; axis is the long centreline

    def overlap_volume(self, other, tol=0.002) -> float:
        if self.radius or other.radius:
            return _cylinder_box(self, other, tol)
        return _box_overlap(self.box, other.box, tol)


def _box_overlap(a, b, tol) -> float:
    dx = min(a[3], b[3]) - max(a[0], b[0])
    dy = min(a[4], b[4]) - max(a[1], b[1])
    dz = min(a[5], b[5]) - max(a[2], b[2])
    if dx > tol and dy > tol and dz > tol:
        return dx * dy * dz
    return 0.0


def _cylinder_box(a: Solid, b: Solid, tol: float) -> float:
    cyl, box = (a, b) if a.radius else (b, a)
    if not cyl.radius:
        return _box_overlap(a.box, b.box, tol)
    # Centreline is the mid-line of the cylinder's AABB along its long axis.
    extents = [cyl.box[3] - cyl.box[0], cyl.box[4] - cyl.box[1], cyl.box[5] - cyl.box[2]]
    axis = int(np.argmax(extents))
    start = [(cyl.box[0] + cyl.box[3]) / 2, (cyl.box[1] + cyl.box[4]) / 2, (cyl.box[2] + cyl.box[5]) / 2]
    end = start[:]
    start[axis] = cyl.box[axis]
    end[axis] = cyl.box[axis + 3]
    # Sample the centreline. A hit closer than the radius is an intersection.
    for t in np.linspace(0, 1, 25):
        point = [s + (e - s) * t for s, e in zip(start, end)]
        closest = [
            min(max(point[0], box.box[0]), box.box[3]),
            min(max(point[1], box.box[1]), box.box[4]),
            min(max(point[2], box.box[2]), box.box[5]),
        ]
        dist = sum((point[i] - closest[i]) ** 2 for i in range(3)) ** 0.5
        if dist < cyl.radius - tol:
            return cyl.radius * cyl.radius * 0.01
    return 0.0


def _matrix(origin, xdir, ydir):
    x = np.array(xdir, dtype=float)
    y = np.array(ydir, dtype=float)
    x /= np.linalg.norm(x)
    y /= np.linalg.norm(y)
    z = np.cross(x, y)
    m = np.eye(4)
    m[0:3, 0] = x
    m[0:3, 1] = y
    m[0:3, 2] = z
    m[0:3, 3] = np.array(origin, dtype=float)
    return m


def _new_file(name: str, description: str):
    model = ifcopenshell.api.project.create_file(version="IFC4")
    project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject", name=name)
    project.Description = description
    ifcopenshell.api.unit.assign_unit(model)
    model.header.file_name.author = ("Khin Mg San",)
    model.header.file_name.organization = ("Independent study",)
    context = ifcopenshell.api.context.add_context(model, context_type="Model")
    body = ifcopenshell.api.context.add_context(
        model, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=context
    )
    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name="Study site — not surveyed")
    building = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuilding", name="Lantern Court House")
    storeys = {}
    for storey_name, elevation in (("Foundation", -0.9), ("Ground Floor", 0.0), ("First Floor", 3.6), ("Roof", 7.2)):
        storey = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuildingStorey", name=storey_name)
        storey.Elevation = elevation
        storeys[storey_name] = storey
    ifcopenshell.api.aggregate.assign_object(model, relating_object=project, products=[site])
    ifcopenshell.api.aggregate.assign_object(model, relating_object=site, products=[building])
    ifcopenshell.api.aggregate.assign_object(model, relating_object=building, products=list(storeys.values()))
    return model, body, storeys


def _place(model, product, matrix):
    ifcopenshell.api.geometry.edit_object_placement(model, product=product, matrix=matrix)


def _contain(model, product, storeys, z_m):
    if z_m < -0.05:
        storey = storeys["Foundation"]
    elif z_m < 3.3:
        storey = storeys["Ground Floor"]
    elif z_m < 6.9:
        storey = storeys["First Floor"]
    else:
        storey = storeys["Roof"]
    ifcopenshell.api.spatial.assign_container(model, products=[product], relating_structure=storey)


def _qto(model, product, name, props):
    qto = ifcopenshell.api.pset.add_qto(model, product=product, name=name)
    ifcopenshell.api.pset.edit_qto(model, qto=qto, properties={k: float(v) for k, v in props.items()})


def _add_wall(model, body, storeys, wall, solids):
    horizontal = (wall.x1 - wall.x0) >= (wall.y1 - wall.y0)
    length = ((wall.x1 - wall.x0) if horizontal else (wall.y1 - wall.y0)) * MM
    thick = ((wall.y1 - wall.y0) if horizontal else (wall.x1 - wall.x0)) * MM
    height = (wall.z1 - wall.z0) * MM
    kind = "IfcRailing" if wall.kind == "railing" else "IfcWall"
    product = ifcopenshell.api.root.create_entity(model, ifc_class=kind, name=wall.id)
    rep = ifcopenshell.api.geometry.add_wall_representation(
        model, context=body, length=length, height=height, thickness=thick
    )
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=rep)
    if horizontal:
        _place(model, product, _matrix((wall.x0 * MM, wall.y0 * MM, wall.z0 * MM), (1, 0, 0), (0, 1, 0)))
    else:
        _place(model, product, _matrix((wall.x1 * MM, wall.y0 * MM, wall.z0 * MM), (0, 1, 0), (-1, 0, 0)))
    _contain(model, product, storeys, wall.z0 * MM)
    mine = [o for o in openings() if o.wall_id == wall.id]
    net = length * height - sum(o.width * o.height for o in mine) * MM * MM
    _qto(model, product, "Qto_WallBaseQuantities", {"Length": length, "Height": height, "Width": thick, "NetSideArea": max(net, 0)})
    solids.append(Solid(wall.id, kind, "architecture", (wall.x0 * MM, wall.y0 * MM, wall.z0 * MM, wall.x1 * MM, wall.y1 * MM, wall.z1 * MM)))
    for opening in mine:
        _add_opening(model, body, storeys, opening, product)


def _add_opening(model, body, storeys, opening, host):
    horizontal = (opening.x1 - opening.x0) >= (opening.y1 - opening.y0)
    if horizontal:
        length = (opening.x1 - opening.x0) * MM
        thick = (opening.y1 - opening.y0) * MM + 0.08
        origin = (opening.x0 * MM, opening.y0 * MM - 0.04, opening.sill_z * MM)
        xdir, ydir = (1, 0, 0), (0, 1, 0)
    else:
        length = (opening.y1 - opening.y0) * MM
        thick = (opening.x1 - opening.x0) * MM + 0.08
        origin = (opening.x1 * MM + 0.04, opening.y0 * MM, opening.sill_z * MM)
        xdir, ydir = (0, 1, 0), (-1, 0, 0)
    void = ifcopenshell.api.root.create_entity(model, ifc_class="IfcOpeningElement", name=f"{opening.tag} void")
    vrep = ifcopenshell.api.geometry.add_wall_representation(
        model, context=body, length=length, height=opening.height * MM, thickness=thick
    )
    ifcopenshell.api.geometry.assign_representation(model, product=void, representation=vrep)
    _place(model, void, _matrix(origin, xdir, ydir))
    _contain(model, void, storeys, opening.sill_z * MM)
    ifcopenshell.api.feature.add_feature(model, feature=void, element=host)
    fill_class = "IfcDoor" if opening.kind in {"door", "slider"} else "IfcWindow"
    fill = ifcopenshell.api.root.create_entity(model, ifc_class=fill_class, name=opening.tag)
    if fill_class == "IfcDoor":
        frep = ifcopenshell.api.geometry.add_door_representation(
            model, context=body, overall_height=opening.height, overall_width=opening.width
        )
    else:
        frep = ifcopenshell.api.geometry.add_window_representation(
            model, context=body, overall_height=opening.height, overall_width=opening.width
        )
    ifcopenshell.api.geometry.assign_representation(model, product=fill, representation=frep)
    _place(model, fill, _matrix((min(opening.x0, opening.x1) * MM, min(opening.y0, opening.y1) * MM, opening.sill_z * MM), xdir, ydir))
    _contain(model, fill, storeys, opening.sill_z * MM)
    ifcopenshell.api.feature.add_filling(model, opening=void, element=fill)


def _profile_rect(model, x_mm, y_mm):
    prof = ifcopenshell.api.profile.add_parameterized_profile(model, ifc_class="IfcRectangleProfileDef")
    prof.XDim = float(x_mm)
    prof.YDim = float(y_mm)
    return prof


def _add_beam(model, body, storeys, beam, solids):
    along_x = (beam.x1 - beam.x0) >= (beam.y1 - beam.y0)
    length = ((beam.x1 - beam.x0) if along_x else (beam.y1 - beam.y0)) * MM
    product = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBeam", name=beam.id)
    rep = ifcopenshell.api.geometry.add_profile_representation(
        model, context=body, profile=_profile_rect(model, BEAM_D, BEAM_W), depth=length, cardinal_point=5
    )
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=rep)
    z_mid = (beam.z0 + beam.z1) / 2 * MM
    if along_x:
        origin = (beam.x0 * MM, (beam.y0 + beam.y1) / 2 * MM, z_mid)
        # local X up, local Y toward -Y, local Z along +X
        _place(model, product, _matrix(origin, (0, 0, 1), (0, -1, 0)))
    else:
        origin = ((beam.x0 + beam.x1) / 2 * MM, beam.y0 * MM, z_mid)
        _place(model, product, _matrix(origin, (0, 0, 1), (1, 0, 0)))
    _contain(model, product, storeys, beam.z0 * MM)
    _qto(model, product, "Qto_BeamBaseQuantities", {"Length": length, "GrossVolume": length * BEAM_W * BEAM_D * MM * MM})
    solids.append(
        Solid(
            beam.id,
            "IfcBeam",
            "structure",
            (min(beam.x0, beam.x1) * MM, min(beam.y0, beam.y1) * MM, beam.z0 * MM, max(beam.x0, beam.x1) * MM, max(beam.y0, beam.y1) * MM, beam.z1 * MM),
        )
    )


def _add_column(model, body, storeys, column, solids):
    product = ifcopenshell.api.root.create_entity(model, ifc_class="IfcColumn", name=column.id)
    height = column.height * MM
    rep = ifcopenshell.api.geometry.add_profile_representation(
        model, context=body, profile=_profile_rect(model, COL, COL), depth=height, cardinal_point=5
    )
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=rep)
    _place(model, product, _matrix((column.cx * MM, column.cy * MM, column.z0 * MM), (1, 0, 0), (0, 1, 0)))
    _contain(model, product, storeys, column.z0 * MM)
    _qto(model, product, "Qto_ColumnBaseQuantities", {"Length": height, "GrossVolume": column.volume})
    half = COL / 2 * MM
    solids.append(
        Solid(column.id, "IfcColumn", "structure", (column.cx * MM - half, column.cy * MM - half, column.z0 * MM, column.cx * MM + half, column.cy * MM + half, column.z1 * MM))
    )


def _add_footing(model, body, storeys, name, cx, cy, solids):
    product = ifcopenshell.api.root.create_entity(model, ifc_class="IfcFooting", name=name)
    depth = (FOOT_TOP - FOOT_BOT) * MM
    rep = ifcopenshell.api.geometry.add_profile_representation(
        model, context=body, profile=_profile_rect(model, FOOT, FOOT), depth=depth, cardinal_point=5
    )
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=rep)
    _place(model, product, _matrix((cx * MM, cy * MM, FOOT_BOT * MM), (1, 0, 0), (0, 1, 0)))
    _contain(model, product, storeys, FOOT_BOT * MM)
    half = FOOT / 2 * MM
    solids.append(Solid(name, "IfcFooting", "structure", (cx * MM - half, cy * MM - half, FOOT_BOT * MM, cx * MM + half, cy * MM + half, FOOT_TOP * MM)))


def _add_slab(model, body, storeys, slab, solids):
    outer = [(p[0] * MM, p[1] * MM) for p in slab.outer]
    if outer[0] != outer[-1]:
        outer.append(outer[0])
    product = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSlab", name=slab.id)
    rep = ifcopenshell.api.geometry.add_slab_representation(model, context=body, depth=slab.thickness * MM, polyline=outer)
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=rep)
    _place(model, product, _matrix((0, 0, slab.z0 * MM), (1, 0, 0), (0, 1, 0)))
    _contain(model, product, storeys, slab.z0 * MM)
    _qto(model, product, "Qto_SlabBaseQuantities", {"GrossArea": slab.area * MM * MM, "NetVolume": slab.area * slab.thickness * MM ** 3})
    for i, hole in enumerate(slab.holes):
        hx = [p[0] for p in hole]
        hy = [p[1] for p in hole]
        x0, x1, y0, y1 = min(hx) * MM, max(hx) * MM, min(hy) * MM, max(hy) * MM
        void = ifcopenshell.api.root.create_entity(model, ifc_class="IfcOpeningElement", name=f"{slab.id} hole {i}")
        vrep = ifcopenshell.api.geometry.add_wall_representation(
            model, context=body, length=x1 - x0, height=slab.thickness * MM + 0.1, thickness=y1 - y0
        )
        ifcopenshell.api.geometry.assign_representation(model, product=void, representation=vrep)
        _place(model, void, _matrix((x0, y0, slab.z0 * MM - 0.05), (1, 0, 0), (0, 1, 0)))
        _contain(model, void, storeys, slab.z0 * MM)
        ifcopenshell.api.feature.add_feature(model, feature=void, element=product)
    # Clash solid is the outer box minus nothing: holes are recorded by not using the full box.
    # Use the net rectangle pieces so a pipe through a courtyard is not a slab clash.
    from cadplatform.massing import _subtract

    outer_box = (min(p[0] for p in slab.outer), min(p[1] for p in slab.outer), max(p[0] for p in slab.outer), max(p[1] for p in slab.outer))
    holes = [(min(p[0] for p in h), min(p[1] for p in h), max(p[0] for p in h), max(p[1] for p in h)) for h in slab.holes]
    for x0, y0, x1, y1 in _subtract(outer_box, holes):
        solids.append(Solid(slab.id, "IfcSlab", "structure", (x0 * MM, y0 * MM, slab.z0 * MM, x1 * MM, y1 * MM, slab.z1 * MM)))


def _add_pipe(model, body, storeys, pipe, solids):
    product = ifcopenshell.api.root.create_entity(model, ifc_class="IfcPipeSegment", name=pipe.id)
    length = pipe.length * MM
    prof = ifcopenshell.api.profile.add_parameterized_profile(model, ifc_class="IfcCircleProfileDef")
    prof.Radius = pipe.diameter / 2
    rep = ifcopenshell.api.geometry.add_profile_representation(model, context=body, profile=prof, depth=max(length, 0.01), cardinal_point=5)
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=rep)
    direction = np.array([pipe.x1 - pipe.x0, pipe.y1 - pipe.y0, pipe.z1 - pipe.z0], dtype=float)
    if np.linalg.norm(direction) < 1:
        direction = np.array([0, 0, 1.0])
    direction = direction / np.linalg.norm(direction)
    # Extrusion is local Z. local X and Y span the circle.
    up = np.array([0, 0, 1.0]) if abs(direction[2]) < 0.9 else np.array([1, 0, 0.0])
    xdir = np.cross(up, direction)
    xdir = xdir / np.linalg.norm(xdir)
    ydir = np.cross(direction, xdir)
    _place(model, product, _matrix((pipe.x0 * MM, pipe.y0 * MM, pipe.z0 * MM), xdir, ydir))
    _contain(model, product, storeys, min(pipe.z0, pipe.z1) * MM)
    _qto(model, product, "Qto_PipeSegmentBaseQuantities", {"Length": length})
    r = pipe.diameter / 2 * MM
    solids.append(
        Solid(
            pipe.id,
            "IfcPipeSegment",
            "mep",
            (
                min(pipe.x0, pipe.x1) * MM - r,
                min(pipe.y0, pipe.y1) * MM - r,
                min(pipe.z0, pipe.z1) * MM - r,
                max(pipe.x0, pipe.x1) * MM + r,
                max(pipe.y0, pipe.y1) * MM + r,
                max(pipe.z0, pipe.z1) * MM + r,
            ),
            radius=r,
        )
    )


def _add_duct(model, body, storeys, duct, solids):
    product = ifcopenshell.api.root.create_entity(model, ifc_class="IfcDuctSegment", name=duct.id)
    length = duct.length * MM
    rep = ifcopenshell.api.geometry.add_profile_representation(
        model, context=body, profile=_profile_rect(model, duct.height, duct.width), depth=length, cardinal_point=5
    )
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=rep)
    direction = np.array([duct.x1 - duct.x0, duct.y1 - duct.y0, duct.z1 - duct.z0], dtype=float)
    direction = direction / np.linalg.norm(direction)
    # Profile X is the duct height, mapped to world Z when the duct is horizontal.
    if abs(direction[2]) < 0.5:
        xdir = (0, 0, 1)
        ydir = tuple(np.cross(direction, xdir))
        _place(model, product, _matrix((duct.x0 * MM, duct.y0 * MM, duct.z0 * MM), xdir, ydir))
    else:
        _place(model, product, _matrix((duct.x0 * MM, duct.y0 * MM, duct.z0 * MM), (1, 0, 0), (0, 1, 0)))
    _contain(model, product, storeys, duct.z0 * MM)
    hx, hy, hz = duct.width / 2 * MM, duct.height / 2 * MM, 0
    # Horizontal duct: width across X if it runs on Y... our duct runs on Y at constant X, so width is X and height is Z.
    solids.append(
        Solid(
            duct.id,
            "IfcDuctSegment",
            "mep",
            (duct.x0 * MM - duct.width / 2 * MM, min(duct.y0, duct.y1) * MM, duct.z0 * MM - duct.height / 2 * MM, duct.x1 * MM + duct.width / 2 * MM, max(duct.y0, duct.y1) * MM, duct.z1 * MM + duct.height / 2 * MM),
        )
    )


def _add_treads(model, body, storeys, solids):
    for i, (x0, x1, z0, z1) in enumerate(stair_treads(), start=1):
        product = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSlab", name=f"Stair tread {i:02d}")
        outer = [(x0 * MM, STAIR_Y0 * MM), (x1 * MM, STAIR_Y0 * MM), (x1 * MM, STAIR_Y1 * MM), (x0 * MM, STAIR_Y0 * MM)]
        # closed ring
        outer = [(x0 * MM, STAIR_Y0 * MM), (x1 * MM, STAIR_Y0 * MM), (x1 * MM, STAIR_Y1 * MM), (x0 * MM, STAIR_Y1 * MM), (x0 * MM, STAIR_Y0 * MM)]
        rep = ifcopenshell.api.geometry.add_slab_representation(model, context=body, depth=(z1 - z0) * MM, polyline=outer)
        ifcopenshell.api.geometry.assign_representation(model, product=product, representation=rep)
        _place(model, product, _matrix((0, 0, z0 * MM), (1, 0, 0), (0, 1, 0)))
        _contain(model, product, storeys, z0 * MM)
        solids.append(Solid(product.Name, "IfcSlab", "structure", (x0 * MM, STAIR_Y0 * MM, z0 * MM, x1 * MM, STAIR_Y1 * MM, z1 * MM)))


def build_architecture(solids):
    model, body, storeys = _new_file(
        "Lantern Court House — architecture",
        "Independent study. Architectural model. Not for construction.",
    )
    for wall in walls():
        _add_wall(model, body, storeys, wall, solids)
    return model


def build_structure(solids):
    model, body, storeys = _new_file(
        "Lantern Court House — structure",
        "Independent study. Preliminary member sizes for coordination, not a structural design.",
    )
    for column in columns():
        _add_column(model, body, storeys, column, solids)
    for beam in beams():
        _add_beam(model, body, storeys, beam, solids)
    for slab in slabs():
        _add_slab(model, body, storeys, slab, solids)
    for name, cx, cy in footings():
        _add_footing(model, body, storeys, name, cx, cy, solids)
    _add_treads(model, body, storeys, solids)
    return model


def build_mep(solids):
    model, body, storeys = _new_file(
        "Lantern Court House — MEP",
        "Independent study. Sanitary, water and one duct run. Not a services design.",
    )
    for pipe in pipes():
        _add_pipe(model, body, storeys, pipe, solids)
    for duct in ducts():
        _add_duct(model, body, storeys, duct, solids)
    return model


def classify(a: Solid, b: Solid, volume: float) -> str:
    pair = {a.ifc_class, b.ifc_class}
    if pair == {"IfcColumn", "IfcSlab"} or pair == {"IfcFooting", "IfcColumn"}:
        return "expected-penetration"
    if "IfcRailing" in pair and "IfcColumn" in pair:
        return "expected-penetration"
    if "IfcPipeSegment" in pair or "IfcDuctSegment" in pair:
        if volume < 0.02 and ("IfcWall" in pair or "IfcSlab" in pair):
            return "service-penetration"
        return "clash"
    if volume < 1e-4:
        return "touch"
    return "clash"


def find_clashes(solids: list[Solid]) -> list[dict]:
    rows = []
    for i, a in enumerate(solids):
        for b in solids[i + 1 :]:
            if a.discipline == b.discipline:
                continue
            volume = a.overlap_volume(b)
            if volume <= 0:
                continue
            kind = classify(a, b, volume)
            if kind == "touch":
                continue
            rows.append(
                {
                    "a": a.name,
                    "b": b.name,
                    "a_class": a.ifc_class,
                    "b_class": b.ifc_class,
                    "disciplines": f"{a.discipline}/{b.discipline}",
                    "volume_m3": round(volume, 5),
                    "class": kind,
                }
            )
    return rows


def validation_errors(model) -> list[str]:
    logger = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(model, logger)
    statements = getattr(logger, "statements", None) or []
    # json_logger stores dicts. Keep anything that is not a remark.
    errors = []
    for item in statements:
        if isinstance(item, dict):
            level = str(item.get("level", item.get("severity", ""))).lower()
            if level in {"error", "critical"}:
                errors.append(str(item)[:240])
        elif "error" in str(item).lower():
            errors.append(str(item)[:240])
    return errors


def geometry_counts(model) -> dict:
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    made = 0
    failed = []
    for product in model.by_type("IfcProduct"):
        if not getattr(product, "Representation", None):
            continue
        try:
            ifcopenshell.geom.create_shape(settings, product)
            made += 1
        except Exception as exc:
            failed.append(f"{product.is_a()} {product.Name}: {exc}")
    return {"solids": made, "failed": failed}


def _mesh_from_model(model, rgb):
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    meshes = []
    for product in model.by_type("IfcProduct"):
        if not getattr(product, "Representation", None):
            continue
        if product.is_a("IfcOpeningElement"):
            continue
        try:
            shape = ifcopenshell.geom.create_shape(settings, product)
        except Exception:
            continue
        verts = np.array(shape.geometry.verts, dtype=float).reshape(-1, 3)
        faces = np.array(shape.geometry.faces, dtype=int).reshape(-1, 3)
        if len(verts) == 0 or len(faces) == 0:
            continue
        mesh = trimesh.Trimesh(verts, faces, process=False)
        color = np.tile(np.array(rgb + (255,), dtype=np.uint8), (len(mesh.vertices), 1))
        mesh.visual.vertex_colors = color
        meshes.append(mesh)
    if not meshes:
        return None
    return trimesh.util.concatenate(meshes)


def write_glb(models: dict, path: Path) -> dict:
    colours = {"architecture": (232, 226, 214), "structure": (150, 156, 162), "mep": (40, 110, 160)}
    scene = trimesh.Scene()
    counts = {}
    for name, model in models.items():
        mesh = _mesh_from_model(model, colours[name])
        if mesh is None:
            continue
        mesh.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
        scene.add_geometry(mesh, geom_name=name, node_name=name)
        counts[name] = int(len(mesh.vertices))
    path.parent.mkdir(parents=True, exist_ok=True)
    scene.export(path)
    return counts


def write_csv(path: Path, summary: dict, clashes: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["item", "value", "unit", "note"])
        writer.writerow(["enclosed_gfa", summary["gfa_enclosed_m2"], "m2", "to wall faces, from the shared model"])
        writer.writerow(["wall_net_area", summary["wall_net_area_m2"], "m2", "openings deducted"])
        for key, value in summary["concrete"].items():
            writer.writerow([key, value, "m3", "preliminary, not engineered"])
        writer.writerow(["pipe_length", summary["pipe_length_m"], "m", "centreline"])
        writer.writerow(["duct_length", summary["duct_length_m"], "m", "centreline"])
        writer.writerow(["hard_clashes", sum(1 for c in clashes if c["class"] == "clash"), "count", "axis-aligned solid intersection"])


def generate(outdir: Path) -> dict:
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    solids: list[Solid] = []
    arch = build_architecture(solids)
    struct = build_structure(solids)
    mep = build_mep(solids)
    models = {"architecture": arch, "structure": struct, "mep": mep}
    report = {"files": {}, "geometry": {}, "validation_errors": {}}
    for name, model in models.items():
        path = outdir / f"LanternCourtHouse-{name}.ifc"
        model.write(str(path))
        reloaded = ifcopenshell.open(str(path))
        report["files"][name] = str(path.name)
        report["geometry"][name] = geometry_counts(reloaded)
        report["validation_errors"][name] = validation_errors(reloaded)
        if report["geometry"][name]["failed"]:
            raise RuntimeError(report["geometry"][name]["failed"][:3])
    clashes = find_clashes(solids)
    hard = [c for c in clashes if c["class"] == "clash"]
    summary = quantity_summary()
    write_csv(outdir / "quantities.csv", summary, clashes)
    (outdir / "clashes.json").write_text(json.dumps({"method": "axis-aligned solids and cylinders written into the IFC", "rows": clashes}, indent=2), encoding="utf-8")
    counts = write_glb(models, outdir / "LanternCourtHouse-federated.glb")
    report["glb_vertices"] = counts
    report["hard_clashes"] = len(hard)
    report["clash_classes"] = {c["class"]: sum(1 for row in clashes if row["class"] == c["class"]) for c in clashes}
    (outdir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if hard:
        raise RuntimeError(f"{len(hard)} unexpected clashes, first: {hard[0]}")
    return report


def seeded_clash_count() -> int:
    """A 110 mm pipe pushed through the grid-2 beam must be reported."""
    from cadplatform.study_house import Pipe

    solids: list[Solid] = []
    build_structure(solids)
    model, body, storeys = _new_file("seed", "Seeded clash check. Not a deliverable.")
    bad = Pipe("SN-SEEDED", "sanitary", 6000, 4350, 3200, 9000, 4350, 3200, 110, "seeded")
    _add_pipe(model, body, storeys, bad, solids)
    return sum(1 for row in find_clashes(solids) if row["class"] == "clash" and "SN-SEEDED" in (row["a"], row["b"]))
