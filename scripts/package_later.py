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
    dxfs = []
    for folder in ("10-reading-room", "11-desk-lamp", "12-stool", "13-crate", "14-barrel"):
        dxfs += list((ROOT / "projects" / folder / "output" / "sheets").glob("*.dxf"))
    if dxfs:
        convert_dwg(dxfs)

    room_lights = [
        {"name": "ceil", "loc": [2.7, 2.1, 2.55], "rot": [0, 0, 0], "energy": 90, "size": 1.1},
        {"name": "win", "loc": [2.5, 0.35, 1.55], "rot": [-1.5708, 0, 0], "energy": 70, "size": 1.5},
    ]
    jobs = [
        {"glb": str(ROOT / "projects/10-reading-room/output/ReadingRoom.glb"), "samples": 48, "hdri": HDRI, "textures": TEX, "lights": room_lights,
         "views": [
             view(ROOT / "projects/10-reading-room/output/presentation/hero.png", [0.7, 0.7, 1.6], [3.6, 3.0, 1.1], 24, exposure=0.55),
             view(ROOT / "projects/10-reading-room/output/presentation/window.png", [3.4, 2.4, 1.5], [2.5, 0.4, 1.4], 32, exposure=0.55),
         ]},
        {"glb": str(ROOT / "projects/11-desk-lamp/output/DeskLamp.glb"), "samples": 48, "hdri": HDRI, "textures": TEX,
         "views": [
             view(ROOT / "projects/11-desk-lamp/output/presentation/hero.png", [0.42, -0.38, 0.22], [0.06, 0, 0.12], 50, exposure=0.35),
             view(ROOT / "projects/11-desk-lamp/output/presentation/shade.png", [0.28, -0.22, 0.2], [0.12, 0, 0.19], 55, exposure=0.2),
         ]},
        {"glb": str(ROOT / "projects/12-stool/output/FourLegStool.glb"), "samples": 32, "hdri": HDRI, "textures": TEX,
         "views": [view(ROOT / "projects/12-stool/output/presentation/hero.png", [0.9, -0.9, 0.55], [0, 0, 0.2], 40)]},
        {"glb": str(ROOT / "projects/13-crate/output/Crate.glb"), "samples": 32, "hdri": HDRI, "textures": TEX, "keep_materials": True,
         "views": [view(ROOT / "projects/13-crate/output/presentation/hero.png", [1.6, -1.4, 0.9], [0.3, 0.2, 0.25], 40)]},
        {"glb": str(ROOT / "projects/14-barrel/output/Barrel-lod0.glb"), "samples": 32, "hdri": HDRI, "textures": TEX,
         "views": [view(ROOT / "projects/14-barrel/output/presentation/hero.png", [1.2, -1.2, 0.7], [0, 0, 0.32], 40)]},
    ]
    for spec in jobs:
        render(spec)

    room = json.loads((ROOT / "projects/10-reading-room/output/summary.json").read_text())
    lamp = json.loads((ROOT / "projects/11-desk-lamp/output/summary.json").read_text())
    stool = json.loads((ROOT / "projects/12-stool/output/summary.json").read_text())
    crate = json.loads((ROOT / "projects/13-crate/output/summary.json").read_text())
    barrel = json.loads((ROOT / "projects/14-barrel/output/summary.json").read_text())

    def meta(number, name, facts):
        return {"number": number, "name": name, "facts": facts, "note": NOTE}

    compose_grid(meta("10", "Reading Room", [("Type", "Interior study"), ("Size", "5.40 × 4.20 × 2.80 m"), ("Area", f"{room['area_m2']} m²"), ("Sheets", "R-101 plan, R-201 elevation, R-301 section"), ("Tools", "Python, ezdxf, Blender"), ("Deliverables", "DXF, DWG, GLB")]),
        [[{"caption": "Interior · Cycles", "image": str(ROOT / "projects/10-reading-room/output/presentation/hero.png")},
          {"caption": "Window wall · Cycles", "image": str(ROOT / "projects/10-reading-room/output/presentation/window.png")}],
         [{"caption": "Plan R-101, 1:50", "image": str(ROOT / "projects/10-reading-room/output/sheets/R-101.png")},
          {"caption": "South elevation R-201", "image": str(ROOT / "projects/10-reading-room/output/sheets/R-201.png")},
          {"caption": "Section R-301", "image": str(ROOT / "projects/10-reading-room/output/sheets/R-301.png")}],
         [{"caption": "Furniture, same sizes as the mesh", "lines": room["furniture"] + room["assumptions"]}]],
        ROOT / "projects/10-reading-room/output/board.png", ROOT / "projects/10-reading-room/output/board.pdf")

    compose_grid(meta("11", "Desk Lamp", [("Type", "Three-solid assembly"), ("Solids", str(lamp["step_solids"])), ("Volume", f"{lamp['volume_mm3']} mm³"), ("Overall", f"{lamp['overall_mm']} mm"), ("Tools", "CadQuery, Blender"), ("Deliverables", "STEP, STL, GLB, sheet")]),
        [[{"caption": "Assembled · Cycles", "image": str(ROOT / "projects/11-desk-lamp/output/presentation/hero.png")},
          {"caption": "Shade · Cycles", "image": str(ROOT / "projects/11-desk-lamp/output/presentation/shade.png")}],
         [{"caption": "Elevation L-101, 1:2", "image": str(ROOT / "projects/11-desk-lamp/output/sheets/L-101.png")},
          {"caption": "Parts", "lines": lamp["parts"] + lamp["assumptions"]}]],
        ROOT / "projects/11-desk-lamp/output/board.png", ROOT / "projects/11-desk-lamp/output/board.pdf")

    compose_grid(meta("12", "Four-leg stool", [("Type", "One solid, drawn"), ("Seat", "360 mm square"), ("Height", f"{stool['height_mm']} mm"), ("Volume", f"{stool['volume_mm3']} mm³"), ("Tools", "CadQuery, Blender"), ("Deliverables", "STEP, STL, GLB, sheet")]),
        [[{"caption": "Cycles still of the solid", "image": str(ROOT / "projects/12-stool/output/presentation/hero.png")},
          {"caption": "Plan and elevation S-101, 1:5", "image": str(ROOT / "projects/12-stool/output/sheets/S-101.png")}],
         [{"caption": "What the solid includes", "lines": ["Seat, four Ø 32 mm legs, four stretchers at 180 mm.", NOTE]}]],
        ROOT / "projects/12-stool/output/board.png", ROOT / "projects/12-stool/output/board.pdf")

    compose_grid(meta("13", "Crate", [("Type", "Game prop, two LODs"), ("Size", "1.00 × 0.70 × 0.55 m"), ("LOD0 faces", str(crate["lod_faces"]["Crate"])), ("LOD1 faces", str(crate["lod_faces"]["Crate-lod1"])), ("Tools", "trimesh, Blender"), ("Deliverables", "GLB, sheet")]),
        [[{"caption": "LOD0 · Cycles, authored plank texture", "image": str(ROOT / "projects/13-crate/output/presentation/hero.png")},
          {"caption": "Sheet C-101", "image": str(ROOT / "projects/13-crate/output/sheets/C-101.png")}],
         [{"caption": "Mesh", "lines": [crate["uv"], "LOD1 is one box of the same outer size.", NOTE]}]],
        ROOT / "projects/13-crate/output/board.png", ROOT / "projects/13-crate/output/board.pdf")

    compose_grid(meta("14", "Barrel", [("Type", "Staves and hoops"), ("LOD0 faces", str(barrel["lod_faces"]["Barrel-lod0"])), ("LOD1 faces", str(barrel["lod_faces"]["Barrel-lod1"])), ("Staves", str(barrel["staves_lod0"])), ("Hoops", str(barrel["hoops"])), ("Tools", "trimesh, Blender"), ("Deliverables", "GLB, sheet")]),
        [[{"caption": "LOD0 · Cycles", "image": str(ROOT / "projects/14-barrel/output/presentation/hero.png")},
          {"caption": "Sheet B-101", "image": str(ROOT / "projects/14-barrel/output/sheets/B-101.png")}],
         [{"caption": "The two files", "lines": ["LOD0: 12 staves and 3 hoops.", "LOD1: 6 staves, no hoops. Same radius and height.", NOTE]}]],
        ROOT / "projects/14-barrel/output/board.png", ROOT / "projects/14-barrel/output/board.pdf")

    # 15: a real audit of the villa model DXF, printed on the board.
    audit = subprocess.run([sys.executable, "-m", "cadplatform.cli", "audit", str(ROOT / "projects/01-luxury-villa/output/LanternCourtHouse-model.dxf")], capture_output=True, text=True, check=True)
    qty = subprocess.run([sys.executable, "-m", "cadplatform.cli", "quantities"], capture_output=True, text=True, check=True)
    (ROOT / "projects/15-cad-cli/output").mkdir(parents=True, exist_ok=True)
    (ROOT / "projects/15-cad-cli/output/audit.json").write_text(audit.stdout)
    (ROOT / "projects/15-cad-cli/output/quantities.json").write_text(qty.stdout)
    audit_data = json.loads(audit.stdout)
    qty_data = json.loads(qty.stdout)
    room_sheet = ROOT / "projects/10-reading-room/output/sheets/R-101.dxf"
    layers = subprocess.run([sys.executable, "-m", "cadplatform.cli", "layers", str(room_sheet), "--require", "A-WALL,A-DIMS,A-TTLB"], capture_output=True, text=True, check=True)
    title = subprocess.run([sys.executable, "-m", "cadplatform.cli", "titleblock", str(room_sheet)], capture_output=True, text=True, check=True)
    (ROOT / "projects/15-cad-cli/output/layers.json").write_text(layers.stdout)
    (ROOT / "projects/15-cad-cli/output/titleblock.json").write_text(title.stdout)
    layer_data = json.loads(layers.stdout)
    title_data = json.loads(title.stdout)
    compose_grid(meta("15", "CAD checks", [("Type", "Command-line tool"), ("Commands", "audit, layers, titleblock, quantities"), ("Tools", "Python, ezdxf"), ("Deliverables", "The module and its tests")]),
        [[{"caption": "Audit of the villa model DXF", "headers": ["ITEM", "VALUE"], "rows": [["Entities", str(audit_data["entities"])], ["Layers", str(audit_data["layers"])], ["Empty layers", str(len(audit_data["empty_layers"]))], ["Audit errors", str(audit_data["audit_errors"])]]},
          {"caption": "Reading-room sheet R-101", "headers": ["CHECK", "RESULT"], "rows": [["Missing layers", ", ".join(layer_data["missing"]) or "none"], ["Author", "yes" if title_data["author"] else "no"], ["Disclaimer", "yes" if title_data["disclaimer"] else "no"]]},
          {"caption": "Quantities from the shared model", "headers": ["ITEM", "VALUE"], "rows": [["Enclosed GFA", f"{qty_data['gfa_enclosed_m2']} m²"], ["Doors", str(qty_data["doors"])], ["Windows", str(qty_data["windows"])], ["Columns", str(qty_data["columns"])]]}],
         [{"caption": "Commands", "lines": ["audit drawing.dxf", "layers drawing.dxf --require A-WALL,A-DIMS", "titleblock drawing.dxf", "quantities --csv out.csv", "layers and titleblock exit 1 when the check fails.", NOTE]}]],
        ROOT / "projects/15-cad-cli/output/board.png", ROOT / "projects/15-cad-cli/output/board.pdf")


if __name__ == "__main__":
    main()
