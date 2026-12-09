# QA — Federated BIM

Score for this issue: **93 / 100**.

| Criterion | Score | Evidence |
| --- | --- | --- |
| Technical accuracy | 23 / 25 | Three IFC4 files, four storeys each, IfcOpenShell validation reports no errors, and every represented product reloads as a solid. |
| Design quality | 16 / 20 | The model matches the house. MEP is a short coordinated study, not a full system. |
| Geometry | 14 / 15 | Openings are IfcOpeningElement voids with doors and windows. Clash volumes come from the same boxes and cylinders. |
| Documentation | 15 / 15 | Brief, material and light notes, clash method, and the missing IfcClash call. |
| Presentation | 10 / 10 | Viewer, an Eevee still, a 2 second turntable, and a board whose renders are the federated GLB. |
| Automation | 10 / 10 | Regenerated in CI. A seeded pipe-through-beam test must find a clash. |
| Originality | 5 / 5 | The house is the original study. |

Not 95: services are a few runs, and the clash check is exact only because the solids are boxes and cylinders.

## Board and 3D files

The board’s exterior, interiors, isometric and exploded view are Eevee frames of `LanternCourtHouse-federated.glb`. Architecture, structure and MEP are offset on the exploded frame. There is no separate electrical mesh. The plan, elevation, section and detail images are the project 01 DXF plots, because this study does not have its own sheets. The zip contains the three IFC files, the GLB, glTF, OBJ and Blender file. It has no DWG, because this project has no DXF.
