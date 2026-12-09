# QA — PDF to DXF

Score for this issue: **82 / 100**.

| Criterion | Score | Evidence |
| --- | --- | --- |
| Technical accuracy | 22 / 25 | Round-trip of a known vector plan, max error 0 mm, seeded duplicate removed, DXF audits clean. |
| Design quality | 14 / 20 | The demo is a clear one-room sheet, not a full drawing set. |
| Geometry | 13 / 15 | Straight segments round-trip. Curves are flattened to the polyline pdfminer already stores. |
| Documentation | 13 / 15 | README states units, scale and what is not converted. |
| Presentation | 6 / 10 | Before/after files, not a visual diff image. |
| Automation | 9 / 10 | CLI, demo builder, pytest, CI. |
| Originality | 5 / 5 | Written for this portfolio. |

What would raise the score: a raster/sketch path with an honest accuracy number, and scale detection from a printed scale bar.
