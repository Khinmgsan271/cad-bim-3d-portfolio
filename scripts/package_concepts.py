#!/usr/bin/env python3
"""Boards, DWG and portable 3D for studies 02, 03, 04, 05 and 06."""

from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from compose_boards import compose_grid, plot_sheet
from export_dwg import convert_dwg

NOTE = "Concept study. Educational, not stamped engineering, not for construction."


def render(spec: dict) -> None:
    path = Path(spec["blend"]).with_name("_render_spec.json")
    path.write_text(json.dumps(spec), encoding="utf-8")
    subprocess.run(
        ["blender", "--background", "--python", str(ROOT / "scripts" / "render_views.py"), "--", str(path)],
        check=True,
    )
    path.unlink(missing_ok=True)


def zip_files(dest: Path, root: Path, paths: list[Path]) -> None:
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            if path.exists():
                archive.write(path, path.relative_to(root).as_posix())
    print("zip", dest.name, dest.stat().st_size)


def view(folder: Path, name, eye, target):
    return {"name": name, "path": str(folder / f"{name}.png"), "eye": eye, "target": target, "lens": 32, "size": [1200, 800]}


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--compose-only", action="store_true")
    args = parser.parse_args()
    if args.compose_only:
        _compose()
        return
    dxfs = []
    for folder in (
        ROOT / "projects" / "02-commercial-tower" / "output",
        ROOT / "projects" / "03-seismic-house" / "output",
        ROOT / "projects" / "05-highway" / "output",
        ROOT / "projects" / "06-drainage" / "output",
    ):
        dxfs.extend(sorted((folder / "sheets").glob("*.dxf")))
    dxfs.append(ROOT / "projects" / "04-pdf-to-dxf" / "demo" / "converted-plan.dxf")
    convert_dwg(dxfs)

    demo = ROOT / "projects" / "04-pdf-to-dxf" / "demo"
    before = demo / "source-plan.png"
    subprocess.run(["pdftoppm", "-png", "-r", "140", "-singlefile", str(demo / "source-plan.pdf"), str(before.with_suffix(""))], check=True)
    after = demo / "converted-plan.png"
    plot_sheet(demo / "converted-plan.dxf", after, dpi=140)
    accuracy = json.loads((demo / "accuracy.json").read_text(encoding="utf-8"))
    acc = accuracy["accuracy"]
    cleanup = accuracy["cleanup"]

    jobs = []

    tower = ROOT / "projects" / "02-commercial-tower" / "output"
    tviews = tower / "presentation"
    jobs.append(
        (
            tower / "CourtlineTower.glb",
            tower / "CourtlineTower.blend",
            tower / "CourtlineTower.obj",
            tower / "CourtlineTower.gltf",
            [
                view(tviews, "hero", [-30, -24, 30], [20, 16, 18]),
                view(tviews, "isometric", [70, -40, 55], [20, 16, 20]),
            ],
        )
    )
    house = ROOT / "projects" / "03-seismic-house" / "output"
    hviews = house / "presentation"
    jobs.append(
        (
            house / "RingTieHouse.glb",
            house / "RingTieHouse.blend",
            house / "RingTieHouse.obj",
            house / "RingTieHouse.gltf",
            [
                view(hviews, "hero", [-8, -8, 6], [5, 4, 1.5]),
                view(hviews, "isometric", [18, -10, 10], [5, 4, 1.5]),
            ],
        )
    )
    road = ROOT / "projects" / "05-highway" / "output"
    rviews = road / "presentation"
    jobs.append(
        (
            road / "ShortCorridor.glb",
            road / "ShortCorridor.blend",
            road / "ShortCorridor.obj",
            road / "ShortCorridor.gltf",
            [view(rviews, "hero", [40, -25, 55], [160, 30, 43]), view(rviews, "isometric", [80, -40, 70], [200, 40, 43])],
        )
    )
    drain = ROOT / "projects" / "06-drainage" / "output"
    dviews = drain / "presentation"
    jobs.append(
        (
            drain / "ThreeCatchmentDrain.glb",
            drain / "ThreeCatchmentDrain.blend",
            drain / "ThreeCatchmentDrain.obj",
            drain / "ThreeCatchmentDrain.gltf",
            [view(dviews, "hero", [15, -12, 22], [45, 0, 18]), view(dviews, "isometric", [30, -18, 28], [70, 0, 18])],
        )
    )
    for glb, blend, obj, gltf, views in jobs:
        render({"glb": str(glb), "blend": str(blend), "obj": str(obj), "gltf": str(gltf), "views": views})

    _compose()


def _compose() -> None:
    tower = ROOT / "projects" / "02-commercial-tower" / "output"
    tviews = tower / "presentation"
    house = ROOT / "projects" / "03-seismic-house" / "output"
    hviews = house / "presentation"
    road = ROOT / "projects" / "05-highway" / "output"
    rviews = road / "presentation"
    drain = ROOT / "projects" / "06-drainage" / "output"
    dviews = drain / "presentation"
    demo = ROOT / "projects" / "04-pdf-to-dxf" / "demo"
    before = demo / "source-plan.png"
    after = demo / "converted-plan.png"
    accuracy = json.loads((demo / "accuracy.json").read_text(encoding="utf-8"))
    acc = accuracy["accuracy"]
    cleanup = accuracy["cleanup"]
    tf = json.loads((tower / "summary.json").read_text(encoding="utf-8"))
    compose_grid(
        {
            "number": "02",
            "name": "Courtline Tower",
            "facts": [
                ("Type", "Concept mixed-use tower"),
                ("Site (concept)", "Not surveyed. No client."),
                ("Area", f"{tf['gfa_m2']:.0f} m² GFA"),
                ("Levels", f"{tf['floors']} floors, {tf['height_m']} m"),
                ("Tools", "Python, ezdxf, ODA File Converter, Blender"),
                ("Deliverables", "DXF, DWG, PDF, GLB, glTF, OBJ, blend"),
            ],
            "note": NOTE,
        },
        [
            [
                {"caption": "Exterior · Cycles · massing GLB", "image": str(tviews / "hero.png")},
                {"caption": "Isometric · same mesh", "image": str(tviews / "isometric.png")},
            ],
            [
                {"caption": "Typical floor T-101 (1:200)", "image": str(tower / "sheets" / "T-101.png")},
                {"caption": "Section T-301 (1:200)", "image": str(tower / "sheets" / "T-301.png")},
                {"caption": "Facade bay T-501 (1:50)", "image": str(tower / "sheets" / "T-501.png")},
                {
                    "caption": "Study summary",
                    "lines": [
                        f"Plate {tf['footprint_m2']:.0f} m². GFA {tf['gfa_m2']:.0f} m².",
                        f"Grid {tf['bay_m']:.0f} m. {tf['columns_per_floor']} columns a floor.",
                        f"Core {tf['core_m'][0]} m by {tf['core_m'][1]} m.",
                        "Risers: plumbing, electrical, two HVAC shafts.",
                        "Not a structural design. Not for construction.",
                    ],
                },
            ],
        ],
        tower / "board.png",
        tower / "board.pdf",
    )

    hf = json.loads((house / "summary.json").read_text(encoding="utf-8"))
    compose_grid(
        {
            "number": "03",
            "name": "Ring Tie House",
            "facts": [
                ("Type", "Educational seismic check"),
                ("Site (concept)", "Not surveyed. No client."),
                ("Area", f"{hf['area_m2']:.0f} m²"),
                ("Levels", "1 storey, 3.0 m"),
                ("Tools", "Python, ezdxf, ODA File Converter, Blender"),
                ("Deliverables", "DXF, DWG, PDF, GLB, glTF, OBJ, blend"),
            ],
            "note": NOTE,
        },
        [
            [
                {"caption": "Frame · Cycles · the study mesh", "image": str(hviews / "hero.png")},
                {"caption": "Isometric", "image": str(hviews / "isometric.png")},
            ],
            [
                {"caption": "Floor plan S-101 (1:50)", "image": str(house / "sheets" / "S-101.png")},
                {"caption": "Column sketch S-501 (1:20)", "image": str(house / "sheets" / "S-501.png")},
                {
                    "caption": "Seismic check, from the script",
                    "headers": ["ITEM", "VALUE"],
                    "rows": [
                        ["Weight", f"{hf['seismic_weight_kN']} kN"],
                        ["Cs assumed", str(hf["Cs"])],
                        ["Base shear", f"{hf['base_shear_kN']} kN"],
                        ["Drift", f"{hf['drift_mm']} mm"],
                        ["Drift ratio", str(hf["drift_ratio"])],
                    ],
                },
                {
                    "caption": "Assumptions",
                    "lines": hf["assumptions"],
                },
            ],
        ],
        house / "board.png",
        house / "board.pdf",
    )

    compose_grid(
        {
            "number": "04",
            "name": "PDF to DXF",
            "facts": [
                ("Type", "Vector PDF converter"),
                ("Input", "A PDF this repo drew"),
                ("Match", f"{acc['matched_within_mm']} of {acc['reference_segments']}"),
                ("Max error", f"{acc['max_error_mm']} mm"),
                ("Tools", "Python, pdfminer, ezdxf, ODA File Converter"),
                ("Deliverables", "DXF, DWG, the source PDF"),
            ],
            "note": "This reads vector paths. It does not read scans, and it is not a vision model.",
        },
        [
            [
                {"caption": "Source PDF, raster of our file", "image": str(before)},
                {"caption": "Converted DXF, plotted", "image": str(after)},
            ],
            [
                {
                    "caption": "What the script does",
                    "lines": [
                        "Read vector paths from the PDF.",
                        "Snap endpoints.",
                        f"Remove duplicates: {cleanup['duplicates_removed']}.",
                        "Write a layered DXF.",
                        "Measure each segment against the reference.",
                    ],
                },
                {
                    "caption": "Measured on this demo",
                    "headers": ["CHECK", "RESULT"],
                    "rows": [
                        ["Segments", str(acc["reference_segments"])],
                        ["Matched", str(acc["matched_within_mm"])],
                        ["Max error", f"{acc['max_error_mm']} mm"],
                        ["Mean error", f"{acc['mean_error_mm']} mm"],
                        ["Duplicates removed", str(cleanup["duplicates_removed"])],
                    ],
                },
                {
                    "caption": "Limits",
                    "lines": [
                        "Not a scanned drawing.",
                        "Hatches and SHX text are not rebuilt.",
                        "The DWG is the converted DXF, saved as AC1032.",
                        "No 3D model belongs to this tool.",
                    ],
                },
            ],
        ],
        demo / "board.png",
        demo / "board.pdf",
    )

    rf = json.loads((road / "summary.json").read_text(encoding="utf-8"))
    compose_grid(
        {
            "number": "05",
            "name": "Short Corridor",
            "facts": [
                ("Type", "Concept alignment"),
                ("Length", f"{rf['length_m']:.0f} m"),
                ("Formation", f"{rf['formation_m']:.0f} m"),
                ("Curve", f"R {rf['curve_radius_m']:.0f} m, L {rf['curve_length_m']} m"),
                ("Tools", "Python, ezdxf, ODA File Converter, Blender"),
                ("Deliverables", "DXF, DWG, PDF, GLB, glTF, OBJ, blend"),
            ],
            "note": "Ground is a function in the script, not a survey.",
        },
        [
            [{"caption": "Corridor mesh · Cycles", "image": str(rviews / "hero.png")}, {"caption": "Same mesh", "image": str(rviews / "isometric.png")}],
            [
                {"caption": "Alignment H-101 (1:2000)", "image": str(road / "sheets" / "H-101.png")},
                {"caption": "Typical sections H-301 (1:200)", "image": str(road / "sheets" / "H-301.png")},
                {
                    "caption": "End-area volumes",
                    "headers": ["ITEM", "VALUE"],
                    "rows": [
                        ["Cut", f"{rf['cut_m3']} m³"],
                        ["Fill", f"{rf['fill_m3']} m³"],
                        ["Net fill", f"{rf['net_m3']} m³"],
                        ["Grades", rf["grades"]],
                    ],
                },
                {"caption": "Assumptions", "lines": rf["assumptions"]},
            ],
        ],
        road / "board.png",
        road / "board.pdf",
    )

    df = json.loads((drain / "summary.json").read_text(encoding="utf-8"))
    compose_grid(
        {
            "number": "06",
            "name": "Three Catchment Drain",
            "facts": [
                ("Type", "Rational-method study"),
                ("Rainfall", f"{df['rainfall_mm_h']} mm/h, assumed"),
                ("Manning n", str(df["manning_n"])),
                ("Slope", "0.5%"),
                ("Tools", "Python, ezdxf, ODA File Converter, Blender"),
                ("Deliverables", "DXF, DWG, PDF, GLB, glTF, OBJ, blend"),
            ],
            "note": NOTE,
        },
        [
            [
                {"caption": "Pipes and chambers · Cycles", "image": str(dviews / "hero.png")},
                {"caption": "Same mesh", "image": str(dviews / "isometric.png")},
            ],
            [
                {"caption": "Network D-101", "image": str(drain / "sheets" / "D-101.png")},
                {"caption": "Manhole D-501 (1:20)", "image": str(drain / "sheets" / "D-501.png")},
                {
                    "caption": "Flows and the pipe that carries them",
                    "headers": ["RUN", "ha", "Q m³/s", "mm"],
                    "rows": [[p["from"], str(p["area_ha"]), str(p["Q_total_m3s"]), str(p["diameter_mm"])] for p in df["pipes"]],
                },
                {"caption": "Assumptions", "lines": df["assumptions"]},
            ],
        ],
        drain / "board.png",
        drain / "board.pdf",
    )

    def bundle(folder: Path, names: list[str], dest: str) -> None:
        paths = []
        seen = set()
        for name in names:
            for path in folder.glob(name):
                if path.resolve() not in seen and path.is_file() and path.suffix != ".zip":
                    seen.add(path.resolve())
                    paths.append(path)
        zip_files(folder / dest, folder, paths)

    bundle(tower, ["CourtlineTower.*", "board.pdf", "sheets/*.dxf", "sheets/*.dwg", "sheets/*.pdf"], "CourtlineTower-files.zip")
    bundle(house, ["RingTieHouse.*", "board.pdf", "summary.json", "sheets/*.dxf", "sheets/*.dwg", "sheets/*.pdf"], "RingTieHouse-files.zip")
    bundle(road, ["ShortCorridor.*", "board.pdf", "summary.json", "sheets/*.dxf", "sheets/*.dwg", "sheets/*.pdf"], "ShortCorridor-files.zip")
    bundle(drain, ["ThreeCatchmentDrain.*", "board.pdf", "summary.json", "sheets/*.dxf", "sheets/*.dwg", "sheets/*.pdf"], "ThreeCatchmentDrain-files.zip")
    bundle(demo, ["*.dxf", "*.dwg", "*.pdf", "board.pdf", "accuracy.json"], "pdf-to-dxf-files.zip")


if __name__ == "__main__":
    main()
