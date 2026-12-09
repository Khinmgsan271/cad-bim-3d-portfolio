# QA — Lantern Court House

Score for this issue: **84 / 100**.

| Criterion | Score | Evidence |
| --- | --- | --- |
| Technical accuracy | 21 / 25 | One geometry model feeds plans, elevations, sections and the schedule. Openings are checked against their host walls. DXF files pass `ezdxf` audit. A few tags sit on walls. |
| Design quality | 16 / 20 | Courtyard, double-height living room and gallery are a coherent house. Some first-floor labels are cramped. |
| Geometry | 12 / 15 | Plans, stair and sections match the storey height. No 3D solid is delivered in this issue. |
| Documentation | 13 / 15 | Notes on every sheet, assumptions in the README, areas in `summary.json`. |
| Presentation | 8 / 10 | Plotted A3 sheets with a title block. Not a rendered building. |
| Automation | 9 / 10 | `scripts/generate_all.py` rebuilds the set. CI compares entity counts with a fresh run. |
| Originality | 5 / 5 | Original plan, not a traced project. |

What would raise the score: cleaner label placement, a coordinated 3D/IFC model, and details that show the full wall buildup without crowding the title block.
