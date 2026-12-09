# QA — Federated BIM

Score for this issue: **92 / 100**.

| Criterion | Score | Evidence |
| --- | --- | --- |
| Technical accuracy | 23 / 25 | Three IFC4 files, four storeys each, IfcOpenShell validation reports no errors, and every represented product reloads as a solid. |
| Design quality | 16 / 20 | The model matches the house. MEP is a short coordinated study, not a full system. |
| Geometry | 14 / 15 | Openings are IfcOpeningElement voids with doors and windows. Clash volumes come from the same boxes and cylinders. |
| Documentation | 15 / 15 | Brief, material and light notes, clash method, and the missing IfcClash call. |
| Presentation | 9 / 10 | Viewer, an Eevee still, and a 2 second turntable encoded with ffmpeg from those frames. |
| Automation | 10 / 10 | Regenerated in CI. A seeded pipe-through-beam test must find a clash. |
| Originality | 5 / 5 | The house is the original study. |

Not 95: services are a few runs, and the clash check is exact only because the solids are boxes and cylinders.
