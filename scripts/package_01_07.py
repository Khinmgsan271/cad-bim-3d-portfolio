#!/usr/bin/env python3
"""Build the 01 and 07 presentation boards, DWG files, and portable 3D."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import zipfile
from pathlib import Path

from collections import Counter

from compose_boards import compose, villa_sheets
from cadplatform.study_house import openings

ROOT = Path(__file__).resolve().parents[1]
BLENDER = "blender"


def _opening_rows(kinds: set[str]) -> list[list[str]]:
    groups = Counter()
    for opening in openings():
        if opening.kind in kinds:
            groups[(opening.kind, int(opening.width), int(opening.height))] += 1
    return [[kind, str(width), str(height), str(qty)] for (kind, width, height), qty in sorted(groups.items())]


def b(x_mm, y_mm, z_mm):
    """Plan millimetres, Z up.

    The GLB stores a Y-up glTF. Blender's importer rotates that back to Z-up,
    so cameras in this script use plan X, plan Y, height.
    """
    return [round(x_mm / 1000, 3), round(y_mm / 1000, 3), round(z_mm / 1000, 3)]


def view(folder: Path, name, eye, target, lens, size):
    return {
        "name": name,
        "path": str(folder / f"{name}.png"),
        "eye": eye,
        "target": target,
        "lens": lens,
        "size": size,
    }


def render(spec: dict) -> None:
    path = Path(spec["blend"]).with_name("_render_spec.json")
    path.write_text(json.dumps(spec), encoding="utf-8")
    subprocess.run(
        [BLENDER, "--background", "--python", str(ROOT / "scripts" / "render_views.py"), "--", str(path)],
        check=True,
    )
    path.unlink(missing_ok=True)


def zip_files(dest: Path, root: Path, paths: list[Path]) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(root).as_posix())
    print("zip", dest, dest.stat().st_size)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-only", action="store_true")
    parser.add_argument("--compose-only", action="store_true")
    args = parser.parse_args()
    if args.compose_only:
        args.render_only = True
    if not args.render_only:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "export_dwg.py")], check=True)
        villa_sheets(ROOT)
    sheets = {
        number: ROOT / "projects" / "01-luxury-villa" / "output" / "presentation" / "sheets" / f"{number}.png"
        for number in ("A-100", "A-101", "A-102", "A-103", "A-201", "A-301", "A-501", "A-502")
    }

    villa = ROOT / "projects" / "01-luxury-villa" / "output"
    views = villa / "presentation" / "views"
    hero = view(views, "hero", b(-14000, -12000, 11000), b(7800, 6300, 3000), 32, [1500, 1000])
    living = view(views, "living", b(2500, 1800, 1600), b(2500, 7200, 1500), 24, [800, 560])
    stair = view(views, "stair", b(6200, 9600, 1600), b(9800, 11000, 2800), 24, [800, 560])
    gallery = view(views, "gallery", b(5600, 6400, 5600), b(10000, 6400, 2200), 24, [800, 560])
    iso = view(views, "isometric", b(34000, -16000, 22000), b(7750, 6300, 3500), 38, [900, 720])
    court = view(views, "court", b(8600, 5200, 1600), b(8600, 7800, 5500), 24, [900, 720])
    if not args.compose_only:
        render(
            {
                "glb": str(villa / "LanternCourtHouse-massing.glb"),
                "blend": str(villa / "LanternCourtHouse-massing.blend"),
                "obj": str(villa / "LanternCourtHouse-massing.obj"),
                "gltf": str(villa / "LanternCourtHouse-massing.gltf"),
                "views": [hero, living, stair, gallery, iso, court],
            }
        )

    bim = ROOT / "projects" / "07-federated-bim" / "output"
    bviews = bim / "presentation" / "views"
    bhero = view(bviews, "hero", hero["eye"], hero["target"], 32, [1500, 1000])
    bliving = view(bviews, "living", living["eye"], living["target"], 28, [800, 560])
    bstair = view(bviews, "stair", stair["eye"], stair["target"], 28, [800, 560])
    bgallery = view(bviews, "gallery", gallery["eye"], gallery["target"], 28, [800, 560])
    biso = view(bviews, "isometric", iso["eye"], iso["target"], 45, [900, 720])
    exploded = view(bviews, "exploded", b(42000, -18000, 28000), b(7750, 6300, 10000), 32, [900, 720])
    if not args.compose_only:
        render(
        {
            "glb": str(bim / "LanternCourtHouse-federated.glb"),
            "blend": str(bim / "LanternCourtHouse-federated.blend"),
            "obj": str(bim / "LanternCourtHouse-federated.obj"),
            "gltf": str(bim / "LanternCourtHouse-federated.gltf"),
            "palette": {
                "architecture": [0.86, 0.83, 0.76],
                "structure": [0.55, 0.58, 0.62],
                "mep": [0.15, 0.42, 0.62],
            },
            "views": [bhero, bliving, bstair, bgallery, biso],
            "explode": [
                {
                    "offsets": [
                        {"name": "structure", "offset": [0, 0, 6.5]},
                        {"name": "mep", "offset": [0, 0, 13.0]},
                    ],
                    "view": exploded,
                }
            ],
        }
    )

    compose(
        {
            "number": "01",
            "name": "Lantern Court House",
            "facts": [
                ("Type", "Architectural drawing study"),
                ("Site (concept)", "Bangkok climate. Not surveyed."),
                ("Area", "308 m² enclosed"),
                ("Levels", "2 storeys and a roof terrace"),
                ("Tools", "Python, ezdxf, ODA File Converter, Blender"),
                ("Deliverables", "DXF, DWG (AC1032), PDF, SVG, GLB, glTF, OBJ, blend"),
            ],
            "note": "Plans are drawn from the model. The pictures are Cycles frames of that model. No generated image.",
        },
        {
            "hero": hero["path"],
            "hero_caption": "Exterior · Cycles · presentation model",
            "interiors": [
                (living["path"], "Living, eye 1.6 m · massing"),
                (stair["path"], "Stair hall · massing"),
                (gallery["path"], "Gallery, first floor · massing"),
            ],
            "plan_a": str(villa / "presentation" / "board" / "plan-gf.png"),
            "plan_b": str(villa / "presentation" / "board" / "plan-ff.png"),
            "plan_caption": "Ground and first floor (1:100)",
            "elevation": str(villa / "presentation" / "board" / "elev-south.png"),
            "elevation_caption": "South elevation (1:100)",
            "section": str(villa / "presentation" / "board" / "section.png"),
            "section_caption": "Section through the court (1:100)",
            "site": str(sheets["A-100"]),
            "roof": str(sheets["A-103"]),
            "site_caption": "Site A-100 1:200 · Roof A-103 1:100",
            "iso": iso["path"],
            "iso_caption": "Isometric · one massing mesh",
            "discipline": court["path"],
            "discipline_caption": "Court, looking west · no discipline split",
            "wall": str(sheets["A-501"]),
            "stair": str(sheets["A-502"]),
            "detail_caption": "Wall section A-501 and stair A-502 (1:20)",
            "door_caption": "Door schedule, grouped from the model",
            "door_headers": ["TYPE", "W mm", "H mm", "QTY"],
            "door_rows": _opening_rows({"door", "slider"}),
            "window_caption": "Window schedule, grouped from the model",
            "window_headers": ["TYPE", "W mm", "H mm", "QTY"],
            "window_rows": _opening_rows({"window"}),
            "summary": [
                "14 A3 sheets plus the model DXF, audited with ezdxf.",
                "Each DXF converted to AutoCAD 2018 DWG (AC1032) and opened back.",
                "Massing GLB, glTF, OBJ and blend are this box model, not an IFC.",
                "Window glass transmits. Door openings are the gaps.",
                "Structural sizes are a study. Not for construction.",
            ],
        },
        villa / "board.png",
        villa / "board.pdf",
    )
    compose(
        {
            "number": "07",
            "name": "Federated BIM",
            "facts": [
                ("Type", "Federated BIM study of the same house"),
                ("Site (concept)", "Shared origin with project 01. Not surveyed."),
                ("Area", "308 m² enclosed"),
                ("Levels", "Foundation, ground, first, roof"),
                ("Tools", "Python, IfcOpenShell, Blender"),
                ("Deliverables", "IFC4, GLB, glTF, OBJ, blend"),
            ],
            "note": "Renders are Eevee frames of the federated GLB. Sheets are the project 01 DXF plots of the same model. No electrical system is modelled.",
        },
        {
            "hero": bhero["path"],
            "hero_caption": "Exterior · Cycles · federated GLB",
            "interiors": [
                (bliving["path"], "Living · architecture mesh"),
                (bstair["path"], "Stair hall · federated model"),
                (bgallery["path"], "Gallery · federated model"),
            ],
            "plan_a": str(sheets["A-101"]),
            "plan_b": str(sheets["A-102"]),
            "plan_caption": "Floor plans from the shared DXF · 1:100",
            "elevation": str(sheets["A-201"]),
            "elevation_caption": "Elevations · 1:100 · shared DXF",
            "section": str(sheets["A-301"]),
            "section_caption": "Sections · 1:100 · level marks on the sheet",
            "site": str(sheets["A-100"]),
            "roof": str(sheets["A-103"]),
            "site_caption": "Site 1:200 · Roof 1:100 · shared DXF",
            "iso": biso["path"],
            "iso_caption": "Isometric · architecture, structure, MEP",
            "discipline": exploded["path"],
            "discipline_caption": "Disciplines offset: walls, structure, MEP",
            "wall": str(sheets["A-501"]),
            "stair": str(sheets["A-502"]),
            "detail_caption": "Wall 1:20 and stair 1:20 · shared DXF",
            "summary": [
                "Three IFC4 files. IfcOpenShell validation reports no errors.",
                "Hard clashes in the delivered model: 0.",
                "MEP is sanitary pipe, one water main and one duct.",
                "No electrical model, so none is drawn.",
                "Member sizes are coordination allowances. Not for construction.",
            ],
        },
        bim / "board.png",
        bim / "board.pdf",
    )

    villa_files = [
        villa / "LanternCourtHouse-model.dxf",
        villa / "LanternCourtHouse-model.dwg",
        villa / "LanternCourtHouse-massing.glb",
        villa / "LanternCourtHouse-massing.gltf",
        villa / "LanternCourtHouse-massing.bin",
        villa / "LanternCourtHouse-massing.obj",
        villa / "LanternCourtHouse-massing.blend",
        villa / "board.pdf",
        villa / "dwg-qa.json",
    ]
    villa_files += list((villa / "sheets").glob("*.dxf"))
    villa_files += list((villa / "sheets").glob("*.dwg"))
    villa_files += list((villa / "sheets").glob("*.pdf"))
    zip_files(villa / "LanternCourtHouse-files.zip", villa, villa_files)

    bim_files = [
        bim / "LanternCourtHouse-architecture.ifc",
        bim / "LanternCourtHouse-structure.ifc",
        bim / "LanternCourtHouse-mep.ifc",
        bim / "LanternCourtHouse-federated.glb",
        bim / "LanternCourtHouse-federated.gltf",
        bim / "LanternCourtHouse-federated.bin",
        bim / "LanternCourtHouse-federated.obj",
        bim / "LanternCourtHouse-federated.blend",
        bim / "quantities.csv",
        bim / "clashes.json",
        bim / "board.pdf",
    ]
    zip_files(bim / "LanternCourtHouse-bim.zip", bim, bim_files)


if __name__ == "__main__":
    main()
