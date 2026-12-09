# QA — Lantern Court House

Score for this issue: **92 / 100**.

| Criterion | Score | Evidence |
| --- | --- | --- |
| Technical accuracy | 23 / 25 | One model feeds the plans, elevations, sections, schedule, details and the massing GLB. DXF files pass audit. The GLB reloads and its extent matches the building. |
| Design quality | 18 / 20 | Room names sit inside their rooms. The gallery and court labels are short so they no longer run together. |
| Geometry | 14 / 15 | Wall gaps are the openings. Glass boxes sit in the windows. The massing is boxes, not a curved or detailed solid. |
| Documentation | 14 / 15 | Notes, assumptions, areas JSON, and a massing note that it is not an IFC. |
| Presentation | 9 / 10 | Fourteen plotted sheets and a three.js orbit view of the massing. |
| Automation | 9 / 10 | Regenerated and compared in CI, including the GLB vertex count. |
| Originality | 5 / 5 | Original plan. |

Not 95: the massing does not cut door leaves or show materials, and the footing is still marked as not engineered. A federated IFC is a separate study.
