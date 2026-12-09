# 07 — Federated BIM, Lantern Court House

Independent study by Khin Mg San. Not a commission and not for construction.

The same house as the drawing set, written as three IFC4 files that share an origin:

- `output/LanternCourtHouse-architecture.ifc` — walls, railings, doors, windows, openings
- `output/LanternCourtHouse-structure.ifc` — columns, beams, slabs, pad footings, stair treads
- `output/LanternCourtHouse-mep.ifc` — sanitary stack and branches, a water main, one supply duct

`output/quantities.csv` is taken from the shared geometry (areas and concrete volumes). `output/clashes.json` lists intersections of those solids. `output/LanternCourtHouse-federated.glb` is the tessellation of the three files for the viewer.

## Clash method

IfcOpenShell 0.9.0.post1 in this project can build a BREP tree, and that tree does not implement `clash_intersection_many`. The check used here intersects the axis-aligned boxes and cylinders that were written into the IFC. For this model that is the real solid, because every wall, slab, beam, column, footing and duct is an axis-aligned box, and every pipe is an axis-aligned cylinder.

Column-through-slab and a railing dying into a column are recorded as expected penetrations. A pipe crossing a 100 mm wall is a service penetration. Anything else is a hard clash. The delivered model has no hard clashes. A test pushes a 110 mm pipe through a beam and requires the checker to find it.

## Limits

Member sizes are coordination allowances, not a calculation. The MEP is one stack, a few branches and one duct, not a full services design. Falls in the roof are still only a note on the drawing; the slab is level.
