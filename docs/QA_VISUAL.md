# Visual QA — project 01 against the owner’s villa reference

The reference is an AI concept sheet marked illustrative. It is a layout and finish target only. Scores are how close each panel is to that sheet’s job. They are not a copy of its pictures, and the sheet’s 420 m² / Yangon figures are not used.

The merge gate is every panel at 8 or above. No run has met it. The branch is not merged.

Gross floor area on this model is the two plates: ground 198.0 m², upper 227.7 m², total **425.7 m²**. The carport is outside those plates. This is a study, not a commission, and not for construction.

## Run 1 — dressing on the old box

9 December 2026. Cycles, AgX, 160 samples, OIDN. The house geometry was still the original study.

| Panel | Score | Why |
| --- | --- | --- |
| Hero exterior | 6 | Real tree, battens, glass rail, pool edge, a box car. Massing was still the old box. |
| Living | 5 | Bright window. Furniture was two boxes. |
| Stair | 3 | Recognisable and dark. |
| Gallery | 3 | Mostly soffit. |
| Ground floor plan | 5 | Rooms and a dimension, with a large white margin. |
| First floor plan | 5 | Same. |
| South elevation | 4 | Hatch and levels, drawn small. No tree or figure. |
| Door schedule | 6 | Marks from the model. |
| Checklist | 5 | Ticks, mostly empty. |

## Run 2 — rebuilt massing, first interiors

Same day. New plates, a 1.8 m south cantilever, fascia, stone, battens, mullions, carport, Poly Haven furniture. The upper south wall was still a solid that buried the glass. The stair lamp blew out magenta. The gallery camera missed the window.

| Panel | Score | Why |
| --- | --- | --- |
| Hero | 7 | Ground, tree, cantilever, fascia, stone, battens, lower mullions. Upper floor read as a blank band. |
| Living | 6 | Real sofa, chair and table, but the sofa showed its back and the stone texture was stretched. |
| Stair | 5 | Open treads and a big opening. The pendant flooded the ceiling pink. |
| Gallery | 4 | A small bed in an empty room. No window in frame. |

## Run 3 — this board

Upper south wall cut for the glass. Lamps limited so they read as fittings. Sofa turned toward the room. Gallery aimed at the glazing. Stills are Cycles on CPU, 72–96 samples, OIDN, AgX, Venice Sunset. Interiors are 24 mm.

| Panel | Score | Why |
| --- | --- | --- |
| Hero exterior | 7 | Cantilever, deep fascia, stone wall, timber battens, mullioned glass on both floors, a glass balcony rail, a real tree, paved terrace and warm light through the glass. The grass is a flat texture. The carport is only a sliver and the car and pool are out of frame. It is still one rectangular volume. |
| Living | 7 | Poly Haven sofa, armchair and coffee table, wood boards, stone at a readable scale, a ceiling cove and a ceiling lamp, mullions, 24 mm. The sofa is an antique painted piece. The rug and plant barely register. |
| Stair | 6 | Open treads, a pendant that is now a lamp rather than a white blob, and a full-height daylight opening. The ceiling is still pink and the treads are plain boards. |
| Upper room | 5 | The mullioned window and the daylight are in frame, on wood flooring, at 24 mm. The bed is cropped to a rail and a mattress corner. The room is otherwise empty and dim. |
| Ground floor plan | 6 | The sheet is cropped to the plate. Furniture, a car, two trees and the pool are drawn. It is a diagram, not a drafted plan. |
| First floor plan | 5 | The cantilever is labelled and the plate fills the frame. The room is almost empty. |
| South elevation | 6 | The elevation fills the frame, with mullions, a roof fascia, level marks, a tree, a person and a car block. The person is a simple silhouette. |
| Openings | 6 | Three openings taken from the new model, with sizes. There is no door-by-door schedule yet. |
| Checklist | 6 | The lines are true of this model. The panel is still a short list. |

Highest score is 7. Nothing is an 8, so this is not merged and it is not the live board.

## What this branch now contains

- `src/cadplatform/villa_v2.py` is the rebuilt plate. `generate_all` writes V-101, V-102, V-201 and V-301 as DXF, PDF and AutoCAD 2018 DWG.
- `scripts/render_villa_v2.py` builds that plate in Blender and places the Poly Haven furniture.
- `scripts/villa_v2_panels.py` draws the tight plan and elevation figures used on the board.
- Credits for the furniture are in `assets/cc0/CREDITS.md`.
