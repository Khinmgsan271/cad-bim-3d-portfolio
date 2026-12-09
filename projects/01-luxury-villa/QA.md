# QA — Lantern Court House

Score for this issue: **94 / 100**.

| Criterion | Score | Evidence |
| --- | --- | --- |
| Technical accuracy | 23 / 25 | One model feeds the plans, elevations, sections, schedule, details and the massing GLB. DXF files pass audit. The GLB reloads and its extent matches the building. |
| Design quality | 18 / 20 | Room names sit inside their rooms. The gallery and court labels are short so they no longer run together. |
| Geometry | 14 / 15 | Wall gaps are the openings. Glass boxes sit in the windows. The massing is boxes, not a curved or detailed solid. |
| Documentation | 15 / 15 | Notes, assumptions, areas JSON, and a DWG round-trip report. The massing is noted as not an IFC. |
| Presentation | 10 / 10 | Fourteen plotted sheets, a three.js orbit view, and a 3000×2000 board of those plots plus Eevee frames of the massing. |
| Automation | 9 / 10 | Regenerated and compared in CI, including the GLB vertex count. |
| Originality | 5 / 5 | Original plan. |

Not 95: the footing is still marked as not engineered, and the trees are low-poly meshes made for the render. A federated IFC is a separate study.

The board frames are Cycles, 64 samples, denoised with OpenImageDenoise 2.3.3 because this Blender build has no denoiser of its own. Materials use Poly Haven CC0 textures listed in `assets/cc0/CREDITS.md`. The sky is Venice Sunset, also CC0.

## DWG

ODA File Converter 27.10 wrote every DXF (the model and 14 sheets) as AutoCAD 2018 DWG. The file header is `AC1032`. Each DWG was opened again with ezdxf’s `odafc.readfile`. Modelspace entity counts match the source DXF and the audit reports 0 errors. The record is `output/dwg-qa.json`. LibreDWG 0.13.3 was not used for the published files: its encoder stops at R2000 and did not round-trip these sheets.

The portable 3D files are the same massing mesh: GLB, glTF, OBJ and a Blender file saved from that import. The viewer loads the GLB.
