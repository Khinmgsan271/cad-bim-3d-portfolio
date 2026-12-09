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

Highest score on run 3 was 7. The owner then changed the gate: run 3 beat the live board, so it was merged. The live board from that merge is `files/01/board.png`.

## Run 4 — three volumes

Same day. The single plate is now a main bar, a lower guest wing, and a stepped upper floor. Gross plates are 192 + 63 + 112 = **367.0 m²**. Hero and stair are 256 samples. Living was re-rendered at 160 after the ceiling was found to be blocking the light. Bedroom is 256. All are OIDN and AgX.

| Panel | Run 3 | Run 4 | Why |
| --- | --- | --- | --- |
| Hero | 7 | 7 | The upper floor stops short and the carport is a separate roof. Stone, battens and mullions remain. The grass scatter is a rectangle of blades, the car reads as a block, and the pool is not in this frame. |
| Living | 7 | 6 | Sofa 02 replaces the antique, and the ceiling is a neutral warm white. Grass blades stand on the floor, and the room is dimmer than run 3. |
| Stair | 6 | 7 | The pink cast is gone. The lamp is warm white and the ceiling is a pale warm grey. The east window is out of frame. |
| Bedroom | 5 | 6 | Bed, mattress, rug, a side table and two lamps, with the south mullions and daylight in frame. One lamp does not sit on a table, and the wardrobe is out of frame. |
| Ground floor plan | 6 | 7 | Wall poche, room names, inner areas, and door swings. A car, a tree and the pool are drawn. |
| First floor plan | 5 | 6 | Bedroom and gallery are named with areas. The cantilever is labelled and the ground plate is dashed. |
| South elevation | 6 | 7 | Three roof heights: wing at 2.90, main at 3.20, upper at 6.60. Tree, car and a person are on the sheet. |
| Doors and windows | 6 | 7 | Eleven marks, D1–D6 and W1–W5, with width, height and where. |
| Summary | 6 | 7 | The panel lists the three plates, the step, the cantilever, the room-area rule and the DWG version. |

Seven panels rose, the hero stayed at 7, and the living room fell by one. The set is higher than run 3. Nothing is an 8.

## What the volume pass contains

- `src/cadplatform/villa_v2.py` is the three-volume model. `generate_all` writes V-101, V-102, V-201, V-301 and V-401 as DXF, PDF and AutoCAD 2018 DWG.
- `scripts/render_villa_v2.py` builds those volumes, scatters grass with geometry nodes, and places Sofa 02 plus the bedroom furniture.
- `scripts/villa_v2_panels.py` draws the poche plans and the stepped elevation used on the board.
- Credits for the furniture are in `assets/cc0/CREDITS.md`.
