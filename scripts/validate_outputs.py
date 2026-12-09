#!/usr/bin/env python3
"""Open every published CAD file and check that it is a real, auditable document."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import ezdxf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def _dxf_facts(path: Path) -> dict:
    doc = ezdxf.readfile(path)
    auditor = doc.audit()
    errors = [str(e) for e in auditor.errors]
    msp = doc.modelspace()
    layers = {layer.dxf.name for layer in doc.layers}
    text = []
    for entity in msp.query("TEXT MTEXT"):
        text.append(entity.dxf.text if entity.dxftype() == "TEXT" else entity.text)
    return {
        "errors": errors,
        "entities": len(list(msp)),
        "layers": sorted(layers),
        "text": "\n".join(text),
        "dims": len(list(msp.query("DIMENSION"))),
    }


def validate_tree(root: Path) -> dict:
    problems = []
    villa = root / "projects" / "01-luxury-villa" / "output"
    model = villa / "LanternCourtHouse-model.dxf"
    if not model.exists():
        problems.append(f"missing {model}")
        return {"problems": problems}
    facts = {"model": _dxf_facts(model)}
    if facts["model"]["errors"]:
        problems.append("model DXF failed audit")
    if "A-WALL" not in facts["model"]["layers"] or "A-DIMS" not in facts["model"]["layers"]:
        problems.append("model DXF is missing wall or dimension layers")
    if facts["model"]["dims"] < 10:
        problems.append("model DXF has too few dimensions")
    if "NOT FOR CONSTRUCTION" not in facts["model"]["text"] and "NOT FOR CONSTRUCTION" not in facts["model"]["text"].upper():
        # The model file uses a single banner. Accept either phrasing.
        if "NOT FOR CONSTRUCTION" not in facts["model"]["text"].upper():
            problems.append("model DXF banner missing")
    sheets = {}
    for dxf in sorted((villa / "sheets").glob("*.dxf")):
        info = _dxf_facts(dxf)
        sheets[dxf.stem] = {"entities": info["entities"], "errors": info["errors"], "dims": info["dims"]}
        if info["errors"]:
            problems.append(f"{dxf.name} failed audit: {info['errors'][:2]}")
        if "Khin Mg San" not in info["text"]:
            problems.append(f"{dxf.name} title block has no author")
        if "NOT FOR CONSTRUCTION" not in info["text"].upper() and "NOT A COMMISSION" not in info["text"].upper():
            problems.append(f"{dxf.name} is missing the study disclaimer")
        pdf = dxf.with_suffix(".pdf")
        svg = dxf.with_suffix(".svg")
        if not pdf.exists() or pdf.read_bytes()[:5] != b"%PDF-":
            problems.append(f"{dxf.stem} PDF missing or not a PDF")
        if not svg.exists() or "<svg" not in svg.read_text(encoding="utf-8")[:500]:
            problems.append(f"{dxf.stem} SVG missing")
    facts["sheets"] = sheets
    for required in ("A-101", "A-502", "A-503", "A-504"):
        if required not in sheets:
            problems.append(f"missing sheet {required}")
    glb = villa / "LanternCourtHouse-massing.glb"
    if not glb.exists() or glb.read_bytes()[:4] != b"glTF":
        problems.append("massing GLB missing or not a glTF binary")
    else:
        import trimesh

        loaded = trimesh.load(glb, force="mesh")
        facts["massing_vertices"] = int(len(loaded.vertices))
        if facts["massing_vertices"] < 500:
            problems.append("massing GLB has too little geometry")
        size = loaded.bounds[1] - loaded.bounds[0]
        if float(max(size)) < 15 or float(max(size)) > 30:
            problems.append(f"massing size looks wrong: {size}")
    demo = root / "projects" / "04-pdf-to-dxf" / "demo"
    accuracy_path = demo / "accuracy.json"
    if not accuracy_path.exists():
        problems.append("pdf2dxf accuracy report missing")
    else:
        accuracy = json.loads(accuracy_path.read_text(encoding="utf-8"))
        facts["pdf2dxf"] = accuracy["accuracy"]
        if accuracy["accuracy"]["max_error_mm"] > 1.0:
            problems.append("pdf2dxf round-trip error is above 1 mm")
        if accuracy["cleanup"]["duplicates_removed"] < 1:
            problems.append("pdf2dxf did not remove the seeded duplicate")
        converted = demo / "converted-plan.dxf"
        info = _dxf_facts(converted)
        if info["errors"]:
            problems.append("converted DXF failed audit")
        if info["entities"] < 5:
            problems.append("converted DXF is empty")
        facts["converted_entities"] = info["entities"]
    summary = json.loads((villa / "summary.json").read_text(encoding="utf-8"))
    if summary["doors"] < 20 or summary["windows"] < 20:
        problems.append("schedule counts look incomplete")
    facts["gfa"] = summary["gfa_enclosed_m2"]
    bim = root / "projects" / "07-federated-bim" / "output"
    if bim.exists():
        import ifcopenshell

        for name in ("architecture", "structure", "mep"):
            ifc = bim / f"LanternCourtHouse-{name}.ifc"
            if not ifc.exists() or not ifc.read_text(encoding="utf-8", errors="ignore").startswith("ISO-10303-21"):
                problems.append(f"{name} IFC missing")
                continue
            opened = ifcopenshell.open(str(ifc))
            if len(opened.by_type("IfcBuildingStorey")) < 4:
                problems.append(f"{name} IFC has no storeys")
        report_path = bim / "report.json"
        if report_path.exists():
            report = json.loads(report_path.read_text(encoding="utf-8"))
            facts["hard_clashes"] = report.get("hard_clashes")
            if report.get("hard_clashes") != 0:
                problems.append("federated model has unexpected hard clashes")
            for name, info in report.get("geometry", {}).items():
                if info.get("failed"):
                    problems.append(f"{name} geometry failed to reload")
        else:
            problems.append("BIM report missing")
        glb = bim / "LanternCourtHouse-federated.glb"
        if not glb.exists() or glb.read_bytes()[:4] != b"glTF":
            problems.append("federated GLB missing")
        if not (bim / "quantities.csv").exists():
            problems.append("quantity CSV missing")
    concepts = {}
    for key, folder in (
        ("tower_gfa", root / "projects" / "02-commercial-tower" / "output" / "summary.json"),
        ("seismic_v", root / "projects" / "03-seismic-house" / "output" / "summary.json"),
        ("earth_cut", root / "projects" / "05-highway" / "output" / "summary.json"),
        ("drain_q", root / "projects" / "06-drainage" / "output" / "summary.json"),
        ("pad_fill", root / "projects" / "08-pad-takeoff" / "output" / "summary.json"),
    ):
        if folder.exists():
            payload = json.loads(folder.read_text(encoding="utf-8"))
            if key == "tower_gfa":
                concepts[key] = payload["gfa_m2"]
            elif key == "seismic_v":
                concepts[key] = payload["base_shear_kN"]
            elif key == "earth_cut":
                concepts[key] = payload["cut_m3"]
            elif key == "pad_fill":
                concepts[key] = payload["fill_m3"]
            else:
                concepts[key] = payload["pipes"][-1]["Q_total_m3s"]
    if concepts:
        facts["concepts"] = concepts
    facts["problems"] = problems
    return facts


def require_packages(root: Path) -> list[str]:
    """Committed DWG, board and portable 3D files. A regenerated tree does not have these."""
    from PIL import Image

    problems = []
    villa = root / "projects" / "01-luxury-villa" / "output"
    bim = root / "projects" / "07-federated-bim" / "output"
    dxfs = [villa / "LanternCourtHouse-model.dxf", *sorted((villa / "sheets").glob("*.dxf"))]
    for dxf in dxfs:
        dwg = dxf.with_suffix(".dwg")
        if not dwg.exists() or dwg.read_bytes()[:6] != b"AC1032":
            problems.append(f"{dxf.name} is missing an AutoCAD 2018 DWG")
    report_path = villa / "dwg-qa.json"
    if not report_path.exists():
        problems.append("DWG round-trip report missing")
    else:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        rows = report.get("files", [])
        if len(rows) != len(dxfs):
            problems.append(f"DWG report covers {len(rows)} files, drawings are {len(dxfs)}")
        for row in rows:
            if row.get("header") != "AC1032" or row.get("audit_errors") != 0 or not row.get("entities"):
                problems.append(f"DWG round-trip incomplete for {row.get('dwg')}")
    packages = {
        villa: [
            "board.png",
            "board.pdf",
            "LanternCourtHouse-massing.blend",
            "LanternCourtHouse-massing.obj",
            "LanternCourtHouse-massing.gltf",
            "LanternCourtHouse-massing.glb",
            "LanternCourtHouse-files.zip",
        ],
        bim: [
            "board.png",
            "board.pdf",
            "LanternCourtHouse-federated.blend",
            "LanternCourtHouse-federated.obj",
            "LanternCourtHouse-federated.gltf",
            "LanternCourtHouse-federated.glb",
            "LanternCourtHouse-bim.zip",
        ],
    }
    for folder, names in packages.items():
        for name in names:
            if not (folder / name).exists():
                problems.append(f"missing {name} in {folder.parent.name}")
        board = folder / "board.png"
        if board.exists():
            with Image.open(board) as image:
                if image.size != (3000, 2000):
                    problems.append(f"{folder.parent.name} board is {image.size}")
        pdf = folder / "board.pdf"
        if pdf.exists() and pdf.read_bytes()[:5] != b"%PDF-":
            problems.append(f"{folder.parent.name} board PDF is not a PDF")
        blend = next(folder.glob("*.blend"), None)
        if blend and not blend.read_bytes().startswith(b"BLENDER"):
            problems.append(f"{blend.name} is not a Blender file")
        obj = next(folder.glob("*.obj"), None)
        if obj and "v " not in obj.read_text(encoding="utf-8", errors="ignore")[:400]:
            problems.append(f"{obj.name} has no vertices")
        gltf = next(folder.glob("*.gltf"), None)
        if gltf:
            payload = json.loads(gltf.read_text(encoding="utf-8"))
            if not payload.get("meshes"):
                problems.append(f"{gltf.name} has no meshes")
    villa_zip = villa / "LanternCourtHouse-files.zip"
    bim_zip = bim / "LanternCourtHouse-bim.zip"
    if villa_zip.exists():
        import zipfile

        names = zipfile.ZipFile(villa_zip).namelist()
        if not any(name.endswith(".dwg") for name in names) or not any(name.endswith(".dxf") for name in names):
            problems.append("villa zip is missing DWG or DXF")
    if bim_zip.exists():
        import zipfile

        names = zipfile.ZipFile(bim_zip).namelist()
        if sum(name.endswith(".ifc") for name in names) < 3 or not any(name.endswith(".glb") for name in names):
            problems.append("BIM zip is missing IFC or GLB")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--compare", type=Path, default=None, help="Other generated tree; entity counts must match.")
    args = parser.parse_args()
    facts = validate_tree(args.root)
    problems = facts.get("problems", [])
    problems.extend(require_packages(args.root))
    if args.compare:
        other = validate_tree(args.compare)
        problems.extend(other.get("problems", []))
        a = {name: row["entities"] for name, row in facts.get("sheets", {}).items()}
        b = {name: row["entities"] for name, row in other.get("sheets", {}).items()}
        if a != b:
            problems.append(f"sheet entity counts differ: {a} vs {b}")
        if facts.get("gfa") != other.get("gfa"):
            problems.append("GFA differs between trees")
        if facts.get("pdf2dxf") != other.get("pdf2dxf"):
            problems.append("pdf2dxf accuracy differs between trees")
        if facts.get("massing_vertices") != other.get("massing_vertices"):
            problems.append("massing vertex counts differ")
        if facts.get("hard_clashes") != other.get("hard_clashes"):
            problems.append("hard clash counts differ")
        if facts.get("concepts") != other.get("concepts"):
            problems.append("concept study totals differ")
    if problems:
        print("VALIDATION FAILED")
        for item in problems:
            print(" -", item)
        return 1
    print("validated", args.root)
    print("sheets", len(facts.get("sheets", {})), "gfa", facts.get("gfa"), "pdf2dxf", facts.get("pdf2dxf"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
