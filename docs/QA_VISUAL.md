# Visual QA — project 01 against the owner’s villa reference

Compared 9 December 2026. The reference is an AI concept sheet marked illustrative. It is a layout and finish target only. Scores are how close each panel is to that sheet’s job, not a copy of its pictures or its 420 m² / Yangon figures.

The gate for merging was every panel at 8 or above. This pass does not meet it, so it is not merged.

| Panel | Score | Why |
| --- | --- | --- |
| Hero exterior | 6 | Cycles, AgX, 160 samples, OIDN, 35 mm, eye height, Venice Sunset HDRI and a warm sun. A Poly Haven island tree, ferns, timber battens, glass balcony, pool edge and a simple car are in the frame. The massing is still the existing box house. The car is four boxes and four cylinders. Grass is a flat texture. |
| Living | 5 | Bright, sharp, and the window shows the site. Furniture is still two boxes. No lamp, rug, or kitchen. |
| Stair | 3 | The stair is recognisable and warm, but the frame is dark and cropped. |
| Gallery | 3 | Mostly soffit and shadow. It does not read as a room. |
| Ground floor plan | 5 | Filled rooms, furniture and a dimension string from the model. A large white margin remains. No trees. |
| First floor plan | 5 | Same as the ground floor. |
| South elevation | 4 | Hatch, openings and level marks are real. The drawing sits small in the panel. No trees or figures. |
| Door schedule | 6 | Header row and marks taken from the model. |
| Checklist | 5 | Tick marks are there. The panel is mostly empty. |

Highest score is 6. Nothing is an 8.

## What changed in this branch

- `scripts/render_villa_quality.py` places the CC0 island tree and fern, plus an authored pool, car and battens, and renders with AgX.
- Assets and credits: Poly Haven island tree 01, fern 02, stone wall.
- The 01 board was recomposed from those stills. It is not on the live site.

## Next pass, if the gate is still the rule

1. A furnished living and a lit stair and gallery, using more CC0 furniture, before another board.
2. Crop the plan and elevation figures so the drawing fills the panel.
3. Do not publish a score of 8 for a panel that is still a box interior.
