# Progress

## Published in this issue

- Study geometry for Lantern Court House (`src/cadplatform/study_house.py`), checked for opening/host consistency.
- 14-sheet A3 drawing set, a true-scale model DXF, and a massing GLB extruded from the same walls and slabs. Each DXF is audited with ezdxf. The GLB reloads in trimesh.
- PDF-to-DXF converter with a ReportLab demo. Round-trip max error on that demo is 0 mm. One seeded duplicate is removed.
- Static portfolio site, CV PDF, GitHub Actions CI (regenerate and compare) and Pages workflow.
- Honest QA notes in each project folder.

## Also published

- 07 federated IFC4: architecture, structure and MEP, quantity CSV, clash list, and a GLB of the three models. IfcOpenShell validation reports no errors. Hard clashes in the delivered model: 0. The GLB is also exported as glTF, OBJ and a Blender file. A presentation board uses Eevee frames of that GLB.
- 09 Kite S1: CadQuery STEP, STL, GLB, Eevee stills and a turntable.
- 01 presentation board, and AutoCAD 2018 DWG for the model and all 14 sheets. The board frames are Cycles renders of the same walls, with Poly Haven CC0 materials and the Venice Sunset HDRI. The hero is an eye-level 35 mm view. Interiors have ceiling and window lights and a timber floor. Elevations on the board have hatch, level marks and a scale bar.
- 02 Courtline Tower: 40 m by 32 m plate, 12 floors, GFA 15,360 m², 8 m grid, core and four risers. Sheets, DWG, GLB and a board.
- 03 Ring Tie House: 10 m by 8 m, six columns. Base shear 108.24 kN from an assumed Cs of 0.12. Drift 2.41 mm. Educational, not a code design.
- 04 board: the real source PDF and the converted DXF. Max error on that demo is 0 mm. The DWG is that DXF saved as AC1032.
- 05 Short Corridor: 600 m, curve length 157.08 m, end-area cut 4,926.6 m³ and fill 12,816.2 m³. Ground is a function in the script.
- 06 Three Catchment Drain: three rectangles, rational method, 450 mm pipes because that is the size whose Manning capacity exceeds the flow.

- 08 Pad takeoff: fill 32.38 m³ and cut 0.07 m³ on a function ground. DXF, DWG, GLB and a board.
- 10 Reading room: plan, elevation and section at 1:50, plus two Cycles views of the same mesh.
- 11 Desk lamp: three STEP solids, a 1:2 elevation, and an exploded GLB.
- 12 Stool: seat, legs and stretchers, with plan and elevation.
- 13 Crate: plank LOD0 and a one-box LOD1. 14 Barrel: 12 staves and 3 hoops, with a 6-stave LOD1.
- 15 `audit`, `layers`, `titleblock` and `quantities`. `layers` and `titleblock` exit 1 on a failed check.

## Not in this issue
- A full five-tool automation suite. 15 is two commands.

## Known limits of the published sheets

- The A3 elevation sheets are still outline drawings. Hatch and level marks are on the presentation board.
- Details are study details, not a specification. The footing is marked conceptual.
- The massing GLB is boxes from the drawing model. Project 07 is the IFC.
- The PDF tool does not read scans.

## QA (honest, this issue)

| Project | Score | Why it is not higher |
| --- | --- | --- |
| 01 Lantern Court House | 94 / 100 | Fourteen sheets, massing GLB, board, and AutoCAD 2018 DWG with a recorded round-trip. The massing is boxes, not an IFC. |
| 04 PDF to DXF | 82 / 100 | Measured vector round-trip and duplicate cleanup. Raster and sketch conversion are not implemented. |
| 07 Federated BIM | 93 / 100 | Valid IFC4, reloaded solids, quantities, clash list, Eevee still, turntable and board. Not 95: short MEP, and clashes are exact for boxes and cylinders rather than IfcClash. |
| 09 Kite S1 | 90 / 100 | Parametric STEP, reimport, Eevee stills and turntable. Not 95: no full drawing pack and no PBR texture maps. |

Rubric used: technical 25, design 20, geometry 15, documentation 15, presentation 10, automation 10, originality 5. Scores are for this issue only.
