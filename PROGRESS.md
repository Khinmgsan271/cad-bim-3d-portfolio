# Progress

## Published in this issue

- Study geometry for Lantern Court House (`src/cadplatform/study_house.py`), checked for opening/host consistency.
- 11-sheet A3 drawing set plus a true-scale model DXF. Each DXF is audited with ezdxf. PDF and SVG plots are written from the same files.
- PDF-to-DXF converter with a ReportLab demo. Round-trip max error on that demo is 0 mm. One seeded duplicate is removed.
- Static portfolio site, CV PDF, GitHub Actions CI (regenerate and compare) and Pages workflow.
- Honest QA notes in each project folder.

## Not in this issue

- 07 federated IFC (architecture, structure, MEP), clash check, quantities, viewer.
- 09 parametric phone (STEP, STL, GLB) and renders from that model.
- 15 batch CAD/BIM library (layer check, title-block fill, quantity export) beyond the generators already used for 01 and 04.
- Projects 02, 03, 05, 06, 08, 10–14. Not started. The site lists them as coming soon.

## Known limits of the published sheets

- A few room labels on the first floor still sit close together (gallery, court, dressing).
- Elevations show opening rectangles, not full material hatching.
- Details are study details, not a specification.
- No 3D model is delivered with the house yet. The BIM issue is the place for that.
- The PDF tool does not read scans.

## QA (honest, this issue)

| Project | Score | Why it is not higher |
| --- | --- | --- |
| 01 Lantern Court House | 84 / 100 | Real coordinated set and audited DXF. Labels are tight in places, details are schematic, and there is no 3D yet. |
| 04 PDF to DXF | 82 / 100 | Measured vector round-trip and duplicate cleanup. Raster and sketch conversion are not implemented. |

Rubric used: technical 25, design 20, geometry 15, documentation 15, presentation 10, automation 10, originality 5. Scores are for this issue only.
