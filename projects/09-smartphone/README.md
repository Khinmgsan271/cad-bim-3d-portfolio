# 09 — Kite S1

Independent product study by Khin Mg San.

CadQuery builds the frame, glass, back, camera island, lenses and buttons. The STEP assembly reimports as nine solids. STL and GLB are tessellations of those solids. Blender Eevee rendered the stills and the turntable frames from the GLB. ffmpeg encoded the video.

| File | What it is |
| --- | --- |
| `output/KiteS1.step` | Assembly, millimetres |
| `output/KiteS1.stl` | Tessellated compound |
| `output/KiteS1.glb` | Assembled viewer model, metres, Y-up |
| `output/KiteS1-exploded.glb` | Same parts moved apart |
| `output/KiteS1-front.svg` | Orthographic plot of the frame |
| `output/turntable.mp4` | 16 frames, 8 fps, from the GLB |

Regenerate the CAD files with `cadplatform.phone.write_outputs`. Re-render with `scripts/render_phone.py` under Blender 4.
