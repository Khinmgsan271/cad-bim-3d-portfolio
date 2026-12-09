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
    facts["problems"] = problems
    return facts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--compare", type=Path, default=None, help="Other generated tree; entity counts must match.")
    args = parser.parse_args()
    facts = validate_tree(args.root)
    problems = facts.get("problems", [])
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
