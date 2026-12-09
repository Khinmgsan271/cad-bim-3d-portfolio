# Research notes for this portfolio

Written before raising the drawing, BIM and 3D studies. Sources are public exam outlines, Blender Studio pipeline pages, IfcOpenShell/Bonsai documentation, and recent remote-job descriptions. Nothing here is a claim that Khin Mg San holds a certificate or a job.

## What remote junior roles actually screen for

Entry CAD/BIM listings in 2026 ask for evidence, not a long software list. A checkable set is a modelled floor, the sheets produced from it, and a schedule that matches the model. Renders alone do not pass a paid test, which is often a marked-up plan plus a template and a request for one level and one titled sheet. ([TaskBider, entry-level CAD/BIM](https://taskbider.com/guides/entry-level-cad-bim-jobs); [TaskBider, first remote BIM job](https://taskbider.com/guides/learning-revit-to-first-remote-bim-job))

Architectural visualisation posts ask for a named render engine, PBR materials, lighting notes, camera records, and native scene files. The artist is expected to flag missing design information and not quietly change structure. ([Wow Remote Teams, architectural 3D artist](https://wowremoteteams.com/blog/architectural-3d-artist-render-job-description/))

A remote structural drafter listing (Uptalent, August 2025) asks for AutoCAD, Revit and Advance Steel, construction drawings, and a portfolio of completed projects. ([Workable listing](https://apply.workable.com/j/EDC7CA9A23))

Implication for this repository: every published project needs files a reviewer can open, a written brief, and an honest limit on what was not engineered.

## Autodesk Certified Professional — AutoCAD for Design and Drafting

The December 2025 ACP outline is the current public objective set. It is a selected-response exam. Autodesk describes the audience as someone with advanced production skill, typically at least two years or about 400 hours. This portfolio does not claim that certificate. The outline is used only as a drafting checklist. ([ACP exam objectives, December 2025, PDF](https://damassets.autodesk.net/content/dam/autodesk/www/campaigns/emea/docs/AutoCAD-ACP-Exam-Objectives_Dec2025.pdf))

| Domain | Weight | What a drawing set should show |
| --- | --- | --- |
| Application and drawing management | 22% | Named layers, linetypes, lineweights, layer filters, UCS, AUDIT, purge |
| Design annotation and detailing | 20% | Dimension, text, leader and table styles; annotative scales |
| Author and edit drawing content | 29% | Blocks and attributes, precise coordinates, hatches, polylines, arrays |
| Configure and manage design output | 16% | Page setups, layouts, viewports, publish to PDF, sheet sets, eTransmit |
| Collaboration | 13% | Xref attach vs overlay, relative paths, PDF import, revision compare |

Older ACP outlines (2020 and 2021) add the same production habits in plainer language: layer states, baseline and continued dimensions, CTB/STB plot styles, and binding an xref so its layer names stay traceable. ([2020 objectives](https://damassets.autodesk.net/content/dam/autodesk/www/training-and-certification/docs/ACP_AutoCAD-for-Design-and-Drafting_Exam-Objectives_102620.pdf))

Category A of this portfolio (projects 01–04) is scored against those habits: DXF that audits cleanly, a layer standard, title blocks, plot sheets, revision P01, and — where a second file is referenced — an Xref with a relative path. DWG itself is not written here. DXF R2010 is the open exchange format AutoCAD opens. That limit is stated on the sheets.

## Blender Studio asset guidelines

Blender Studio’s public pipeline pages are the reference for projects 09–14.

Naming ([studio.blender.org/tools/naming-conventions](https://studio.blender.org/tools/naming-conventions/introduction)):

- Lower case, no spaces, underscores inside a name, dashes between fields.
- Asset files: `{type}-{name}-{task}.blend`
- Renders and turntables carry a version: `char-gabby-shading-v001.mp4`

Folders ([project files structure](https://studio.blender.org/tools/pipeline/file-and-naming-conventions/project-files-folder-structure)): `pro/assets/{chars,props,sets,lib}`, with `maps/` for textures. This repository is smaller, so each project folder mirrors that idea: source, maps, renders, and a published GLB.

Modelling handover ([modeling](https://studio.blender.org/tools/pipeline-overview/asset-creation/modeling)):

- Merge by distance, consistent normals, applied scale.
- UVs with limited stretch and a stated texel density.
- Placeholder materials before shading.
- Quads where the mesh will deform. Hard-surface CAD tessellation is triangles; that is documented rather than pretended to be a retopo.

Shading ([shading](https://studio.blender.org/tools/pipeline-overview/asset-creation/shading)): UVs, color attributes, and bakes (high to low, or procedural to texture). Game projects 13–14 need those bakes, a poly budget, and LODs. Product projects 09–12 need a written material and light rig, not only a beauty still.

## IfcOpenShell and Bonsai

IfcOpenShell 0.9 is the library this repository uses. The project documents it as a BIM authoring stack: IFC2X3, IFC4 and IFC4.3, validation (the same family of checks as buildingSMART), quantities, and clash detection through IfcClash. Bonsai is the Blender add-on for graphical authoring. ([IfcOpenShell introduction](https://docs.ifcopenshell.org/introduction.html); [Bonsai on extensions.blender.org](https://extensions.blender.org/add-ons/bonsai/))

Bonsai’s own tutorial outline for a multi-unit project asks for discipline models, clash detection, BCF issue tracking, and quantity takeoff. ([project4 tutorial, IfcOpenShell 0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/docs/tutorials/project4.rst))

Practice that changes how project 07 is built:

- Prefer IFC4 solids and extrusions over a single huge tessellated file. Bonsai’s large-model guide says the wrong export (faceted BRep instead of solids) can double the file, and that federation should be many small models by discipline, storey or task — not one giant file. ([Dealing with large models](https://docs-unstable.bonsaibim.org/guides/viewing/dealing_with_large_models.html))
- Link models for coordination when you do not need to edit them. Author the discipline file, federate for review.
- Quantities belong in Qto property sets and in a schedule a reviewer can diff against the geometry.
- Clash sets are discipline pairs (architecture–structure, structure–MEP), with expected penetrations labelled, not hidden.

Honest limit in this environment: IfcOpenShell 0.9.0.post1’s OpenCascade BREP tree does not implement `clash_intersection_many`. Project 07 therefore intersects the axis-aligned boxes and cylinders that were written into the IFC, and says so. It does not claim an IfcClash run that did not happen. Bonsai is not installed here; the IFC is still the file Bonsai would open.

## How the 12-point checklist maps to those sources

| Checklist item | Why it is on the page |
| --- | --- |
| Original documented brief | Job posts ask what you did, and visualisation posts ask you not to invent missing design data. |
| Editable source | ACP and BIM tests both fail if the reviewer cannot open the file. |
| Accurate geometry and dimensions | ACP annotation domain; BIM schedules must match the model. |
| Professional sheets | The paid AutoCAD/BIM test is a titled sheet, not a render. |
| Renders from the real geometry | 3D posts require the still to match the model. No substitute image. |
| Topology and optimisation | Blender Studio handover: normals, scale, poly count, UVs where a mesh deforms or is textured. |
| Material and lighting notes | Named in visualisation job descriptions and Blender shading handover. |
| Assumptions and validation | Structural and services work must say what was not calculated. AUDIT for drawings; IFC validation and a clash list for BIM. |
| Interactive viewer | Lets a reviewer orbit the same mesh that was exported. |
| Short demo video | Blender Studio publishes turntables as versioned exports. ffmpeg assembles frames rendered from the model. |
| Git history and docs | Sheet sets and models are revised. P01 is a revision, not a fake issue history. |
| QA report | A score with the reason it is not 95. |

## Portfolio-wide targets, and what “honestly achievable” means here

The brief asks, as far as free tools allow, for 15 projects, 80–120 sheets, 60–90 renders, 8–10 animations, 15 interactive models, 15 case studies and 5 automation tools.

This repository will not invent that count. A project is added to the site only when its files exist and CI has checked them. Category A can approach a real sheet set with ezdxf. Category B can approach IFC4, quantities and a documented clash method with IfcOpenShell. Categories C and D can approach Blender Studio handover only where CadQuery or Blender actually produced the mesh, the materials and the frames. Category E is one library with real commands, not five renamed scripts.

Structural members drawn or modelled here are study sizes for coordination. They are not a structural design and not for construction.
