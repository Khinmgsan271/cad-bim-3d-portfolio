# 01 — Lantern Court House

Independent architectural study by Khin Mg San. Not a commission. Not for construction.

A two-storey courtyard house for a hot-humid climate assumption (Bangkok). Ground floor courtyard, double-height living room, first-floor gallery, balcony over the entry. No surveyed site.

## Files

- `output/LanternCourtHouse-model.dxf` — true scale, millimetres. This is the file to measure.
- `output/LanternCourtHouse-massing.glb` — the same walls, slabs, columns and stair, as boxes. Not an IFC.
- `output/sheets/A-000` … `A-504` — DXF, PDF, SVG and PNG of each A3 sheet.
- `output/summary.json` — areas and counts taken from the same model as the drawings.

Sheets: cover, notes, conceptual site plan, ground floor, first floor, roof, two elevation sheets, sections, schedules, wall and parapet details.

## Assumptions

- External walls 200 mm, internal walls 100 mm, columns 300×300 on the grid.
- Floor-to-floor 3600 mm. Stair: 20 risers × 180 mm, 19 treads × 260 mm.
- Room areas are to wall faces. Columns are not deducted.
- Structural sizes are coordination allowances, not a calculation.
- Roof falls of 1:100 are in screed. The slab is drawn level.
- Site setbacks on A-100 are compositional, not a compliance check.

Regenerate from the repository root with `python scripts/generate_all.py`.
