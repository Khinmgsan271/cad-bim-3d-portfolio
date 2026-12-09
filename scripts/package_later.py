#!/usr/bin/env python3
"""Boards, DWG and Cycles stills for studies 08 and 10–15."""

from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from compose_boards import compose_grid
from export_dwg import convert_dwg
from render_all_cycles import denoise

ASSETS = ROOT / "assets" / "cc0"
TEX = {
    "plaster": str(ASSETS / "plastered_wall_diff_1k.jpg"),
    "timber": str(ASSETS / "wood_floor_deck_diff_1k.jpg"),
    "concrete": str(ASSETS / "concrete_floor_worn_001_diff_1k.jpg"),
    "metal": str(ASSETS / "metal_plate_diff_1k.jpg"),
    "grass": str(ASSETS / "grass_ground_diff_1k.jpg"),
}
HDRI = str(ASSETS / "venice_sunset_1k.hdr")
NOTE = "Concept study. Educational, not stamped engineering, not for construction."


def render(spec):
    path = Path("/tmp/later-spec.json")
    path.write_text(json.dumps(spec))
    subprocess.run(["blender", "--background", "--python", str(ROOT / "scripts" / "render_cycles.py"), "--", str(path)], check=True)
    for view in spec["views"]:
        denoise(Path(view["path"]))


def view(path, eye, target, lens=35, size=(1000, 700), exposure=0.2):
    return {"name": "hero", "path": str(path), "eye": eye, "target": target, "lens": lens, "size": list(size), "exposure": exposure}


def main() -> None:
    dxfs = list((ROOT / "projects" / "08-pad-takeoff" / "output" / "sheets").glob("*.dxf"))
    dxfs += list((ROOT / "projects" / "10-reading-room" / "output" / "sheets").glob("*.dxf"))
    if dxfs:
        convert_dwg(dxfs)

    jobs = [
        {"glb": str(ROOT / "projects/08-pad-takeoff/output/PadTakeoff.glb"), "samples": 32, "hdri": HDRI, "textures": TEX,
         "views": [view(ROOT / "projects/08-pad-takeoff/output/presentation/hero.png", [4, -8, 6], [12, 8, 0.4], 28)]},
        {"glb": str(ROOT / "projects/10-reading-room/output/ReadingRoom.glb"), "samples": 48, "hdri": HDRI, "textures": TEX, "interior_lights": True,
         "views": [view(ROOT / "projects/10-reading-room/output/presentation/hero.png", [2.6, 1.4, 1.55], [1.6, 3.0, 0.7], 28, exposure=0.8)]},
        {"glb": str(ROOT / "projects/11-desk-lamp/output/DeskLamp.glb"), "samples": 48, "hdri": HDRI, "textures": TEX, "override": "furniture",
         "views": [view(ROOT / "projects/11-desk-lamp/output/presentation/hero.png", [0.35, -0.4, 0.28], [0.04, 0, 0.12], 50, exposure=0.4)]},
        {"glb": str(ROOT / "projects/12-stool/output/FourLegStool.glb"), "samples": 32, "hdri": HDRI, "textures": TEX, "override": "furniture",
         "views": [view(ROOT / "projects/12-stool/output/presentation/hero.png", [0.9, -0.9, 0.55], [0, 0, 0.15], 40)]},
        {"glb": str(ROOT / "projects/13-crate/output/Crate.glb"), "samples": 32, "hdri": HDRI, "textures": TEX,
         "views": [view(ROOT / "projects/13-crate/output/presentation/hero.png", [1.4, -1.3, 0.8], [0, 0, 0.25], 40)]},
        {"glb": str(ROOT / "projects/14-barrel/output/Barrel-lod0.glb"), "samples": 32, "hdri": HDRI, "textures": TEX, "override": "frame",
         "views": [view(ROOT / "projects/14-barrel/output/presentation/hero.png", [1.1, -1.1, 0.6], [0, 0, 0.3], 40)]},
    ]
    for spec in jobs:
        render(spec)

    pad = json.loads((ROOT / "projects/08-pad-takeoff/output/summary.json").read_text())
    room = json.loads((ROOT / "projects/10-reading-room/output/summary.json").read_text())
    lamp = json.loads((ROOT / "projects/11-desk-lamp/output/summary.json").read_text())
    stool = json.loads((ROOT / "projects/12-stool/output/summary.json").read_text())
    crate = json.loads((ROOT / "projects/13-crate/output/summary.json").read_text())
    barrel = json.loads((ROOT / "projects/14-barrel/output/summary.json").read_text())

    def meta(number, name, facts):
        return {"number": number, "name": name, "facts": facts, "note": NOTE}

    compose_grid(meta("08", "Pad Takeoff", [("Type", "Quantity takeoff"), ("Pad", "12 m by 10 m at 0.55 m"), ("Cut", f"{pad['cut_m3']} m³"), ("Fill", f"{pad['fill_m3']} m³"), ("Tools", "Python, ezdxf, Blender"), ("Deliverables", "DXF, DWG, GLB")]),
        [[{"caption": "Existing and proposed surfaces · Cycles", "image": str(ROOT / "projects/08-pad-takeoff/output/presentation/hero.png")},
          {"caption": "Plan Q-101", "image": str(ROOT / "projects/08-pad-takeoff/output/sheets/Q-101.png")}],
         [{"caption": "Computed volumes", "headers": ["ITEM", "VALUE"], "rows": [["Cells", str(pad["cells"])], ["Cut", f"{pad['cut_m3']} m³"], ["Fill", f"{pad['fill_m3']} m³"], ["Net fill", f"{pad['net_m3']} m³"]]},
          {"caption": "Assumptions", "lines": pad["assumptions"]}]],
        ROOT / "projects/08-pad-takeoff/output/board.png", ROOT / "projects/08-pad-takeoff/output/board.pdf")

    compose_grid(meta("10", "Reading Room", [("Type", "One-room interior"), ("Size", "5.40 × 4.20 × 2.80 m"), ("Area", f"{room['area_m2']} m²"), ("Tools", "Python, ezdxf, Blender"), ("Deliverables", "DXF, DWG, GLB")]),
        [[{"caption": "Interior · Cycles", "image": str(ROOT / "projects/10-reading-room/output/presentation/hero.png")},
          {"caption": "Plan R-101 (1:50)", "image": str(ROOT / "projects/10-reading-room/output/sheets/R-101.png")}],
         [{"caption": "What is in the model", "lines": ["One window, 1.80 m wide.", "Sofa 2.00 × 0.85 m.", "Table 1.40 × 0.80 m.", "Timber floor, plaster walls.", NOTE]}]],
        ROOT / "projects/10-reading-room/output/board.png", ROOT / "projects/10-reading-room/output/board.pdf")

    compose_grid(meta("11", "Desk Lamp", [("Type", "Parametric solid"), ("Volume", f"{lamp['volume_mm3']} mm³"), ("Triangles", str(lamp["triangles"])), ("Tools", "CadQuery, Blender"), ("Deliverables", "STEP, STL, GLB")]),
        [[{"caption": "Cycles still of the solid", "image": str(ROOT / "projects/11-desk-lamp/output/presentation/hero.png")},
          {"caption": "Parts", "lines": lamp["parts"] + lamp["assumptions"]}]],
        ROOT / "projects/11-desk-lamp/output/board.png", ROOT / "projects/11-desk-lamp/output/board.pdf")

    compose_grid(meta("12", "Four-leg stool", [("Type", "Parametric solid"), ("Seat", "360 mm square"), ("Height", f"{stool['height_mm']} mm"), ("Volume", f"{stool['volume_mm3']} mm³"), ("Tools", "CadQuery, Blender"), ("Deliverables", "STEP, STL, GLB")]),
        [[{"caption": "Cycles still of the solid", "image": str(ROOT / "projects/12-stool/output/presentation/hero.png")},
          {"caption": "Note", "lines": [f"{stool['triangles']} triangles in the GLB.", NOTE]}]],
        ROOT / "projects/12-stool/output/board.png", ROOT / "projects/12-stool/output/board.pdf")

    compose_grid(meta("13", "Crate", [("Type", "Game prop"), ("Size", "1.00 × 0.70 × 0.55 m"), ("UV", crate["uv"]), ("Tools", "trimesh, Blender"), ("Deliverables", "GLB")]),
        [[{"caption": "Cycles still", "image": str(ROOT / "projects/13-crate/output/presentation/hero.png")},
          {"caption": "Mesh", "lines": ["Box UV, one triangle per face.", "Texture is a flat authored plank colour, not a photo.", NOTE]}]],
        ROOT / "projects/13-crate/output/board.png", ROOT / "projects/13-crate/output/board.pdf")

    compose_grid(meta("14", "Barrel LODs", [("Type", "Two levels of detail"), ("LOD0 faces", str(barrel["lod_faces"]["Barrel-lod0"])), ("LOD1 faces", str(barrel["lod_faces"]["Barrel-lod1"])), ("Size", "Ø 0.56 m, 0.72 m tall"), ("Tools", "trimesh, Blender"), ("Deliverables", "GLB")]),
        [[{"caption": "LOD0 · Cycles", "image": str(ROOT / "projects/14-barrel/output/presentation/hero.png")},
          {"caption": "The two files", "lines": ["Same radius and height.", "LOD0 has 16 sections.", "LOD1 has 6 sections.", NOTE]}]],
        ROOT / "projects/14-barrel/output/board.png", ROOT / "projects/14-barrel/output/board.pdf")

    # 15: a real audit of the villa model DXF, printed on the board.
    audit = subprocess.run([sys.executable, "-m", "cadplatform.cli", "audit", str(ROOT / "projects/01-luxury-villa/output/LanternCourtHouse-model.dxf")], capture_output=True, text=True, check=True)
    qty = subprocess.run([sys.executable, "-m", "cadplatform.cli", "quantities"], capture_output=True, text=True, check=True)
    (ROOT / "projects/15-cad-cli/output").mkdir(parents=True, exist_ok=True)
    (ROOT / "projects/15-cad-cli/output/audit.json").write_text(audit.stdout)
    (ROOT / "projects/15-cad-cli/output/quantities.json").write_text(qty.stdout)
    audit_data = json.loads(audit.stdout)
    qty_data = json.loads(qty.stdout)
    compose_grid(meta("15", "CAD checks", [("Type", "Command-line tool"), ("Commands", "audit, quantities"), ("Tools", "Python, ezdxf"), ("Deliverables", "The module and its tests")]),
        [[{"caption": "Audit of the villa model DXF", "headers": ["ITEM", "VALUE"], "rows": [["Entities", str(audit_data["entities"])], ["Layers", str(audit_data["layers"])], ["Empty layers", str(len(audit_data["empty_layers"]))], ["Audit errors", str(audit_data["audit_errors"])]]},
          {"caption": "Quantities from the shared model", "headers": ["ITEM", "VALUE"], "rows": [["Enclosed GFA", f"{qty_data['gfa_enclosed_m2']} m²"], ["Doors", str(qty_data["doors"])], ["Windows", str(qty_data["windows"])]]}],
         [{"caption": "How to run it", "lines": ["python -m cadplatform.cli audit drawing.dxf", "python -m cadplatform.cli quantities", "audit lists layers with no modelspace entities.", "quantities reads the house model, not a typed-in total.", NOTE]}]],
        ROOT / "projects/15-cad-cli/output/board.png", ROOT / "projects/15-cad-cli/output/board.pdf")


if __name__ == "__main__":
    main()
