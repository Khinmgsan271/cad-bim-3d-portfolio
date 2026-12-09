"""CAD checks used by project 15.

    python -m cadplatform.cli audit drawing.dxf
    python -m cadplatform.cli layers drawing.dxf --require A-WALL,A-DIMS
    python -m cadplatform.cli titleblock drawing.dxf
    python -m cadplatform.cli quantities --csv quantities.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import ezdxf

from cadplatform.study_house import quantity_summary


def _texts(path: str) -> str:
    doc = ezdxf.readfile(path)
    lines = []
    for entity in doc.modelspace().query("TEXT MTEXT"):
        lines.append(entity.dxf.text if entity.dxftype() == "TEXT" else entity.text)
    return "\n".join(lines)


def audit_file(path: str) -> dict:
    doc = ezdxf.readfile(path)
    used = {entity.dxf.layer for entity in doc.modelspace()}
    empty = sorted(
        layer.dxf.name
        for layer in doc.layers
        if layer.dxf.name not in used and layer.dxf.name != "0"
    )
    return {
        "dxf": path,
        "entities": len(list(doc.modelspace())),
        "layers": len(list(doc.layers)),
        "empty_layers": empty,
        "audit_errors": len(doc.audit().errors),
    }


def layer_check(path: str, required: list[str]) -> dict:
    doc = ezdxf.readfile(path)
    present = {layer.dxf.name for layer in doc.layers}
    missing = [name for name in required if name not in present]
    return {"dxf": path, "missing": missing, "ok": not missing}


def titleblock_check(path: str) -> dict:
    blob = _texts(path)
    report = {
        "dxf": path,
        "author": "Khin Mg San" in blob,
        "disclaimer": "NOT FOR CONSTRUCTION" in blob.upper(),
    }
    report["ok"] = report["author"] and report["disclaimer"]
    return report


def quantity_rows() -> dict:
    summary = quantity_summary()
    return {
        "gfa_enclosed_m2": summary["gfa_enclosed_m2"],
        "doors": summary["doors"],
        "windows": summary["windows"],
        "columns": summary["columns"],
    }


STANDARD_LAYERS = ("A-WALL", "A-ANNO", "A-DIMS", "A-TTLB")


def plot_folder(folder: str, dest: str) -> list[str]:
    """Write a PDF for every DXF in a folder, using the same plotter as the sheets."""
    from cadplatform.dxfutil import export_plots

    made = []
    out = Path(dest)
    out.mkdir(parents=True, exist_ok=True)
    for dxf in sorted(Path(folder).glob("*.dxf")):
        doc = ezdxf.readfile(dxf)
        target = out / dxf.stem
        export_plots(doc, target, png=False)
        made.append(str(target.with_suffix(".pdf")))
    return made


def fix_layers(source: str, dest: str) -> dict:
    """Add missing standard layers. Entities already in the file are left where they are."""
    doc = ezdxf.readfile(source)
    added = []
    for name in STANDARD_LAYERS:
        if name not in doc.layers:
            doc.layers.add(name)
            added.append(name)
    Path(dest).parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(dest)
    return {"source": source, "dest": dest, "added": added}


def ifc_quantities(path: str) -> dict:
    """Count IfcProduct types in one IFC file. No cost and no wastage."""
    import ifcopenshell

    model = ifcopenshell.open(path)
    counts: dict[str, int] = {}
    for product in model.by_type("IfcProduct"):
        kind = product.is_a()
        counts[kind] = counts.get(kind, 0) + 1
    return {"ifc": path, "products": sum(counts.values()), "by_type": counts}


def write_ifc_csv(ifc_path: str, csv_path: str) -> dict:
    report = ifc_quantities(ifc_path)
    with Path(csv_path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["type", "count"])
        for kind, count in sorted(report["by_type"].items()):
            writer.writerow([kind, count])
    return report


def write_quantities_csv(path: str) -> None:
    rows = quantity_rows()
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["item", "value"])
        for key, value in rows.items():
            writer.writerow([key, value])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cadplatform")
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit")
    audit.add_argument("dxf")
    layers = sub.add_parser("layers")
    layers.add_argument("dxf")
    layers.add_argument("--require", required=True, help="Comma-separated layer names")
    title = sub.add_parser("titleblock")
    title.add_argument("dxf")
    quantities = sub.add_parser("quantities")
    quantities.add_argument("--csv")
    plot = sub.add_parser("plot")
    plot.add_argument("folder")
    plot.add_argument("dest")
    fixer = sub.add_parser("fix-layers")
    fixer.add_argument("source")
    fixer.add_argument("dest")
    ifc = sub.add_parser("ifc-qto")
    ifc.add_argument("ifc")
    ifc.add_argument("--csv", required=True)
    args = parser.parse_args(argv)
    if args.command == "audit":
        print(json.dumps(audit_file(args.dxf), indent=2))
        return 0
    if args.command == "layers":
        report = layer_check(args.dxf, [name.strip() for name in args.require.split(",") if name.strip()])
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    if args.command == "titleblock":
        report = titleblock_check(args.dxf)
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    if args.command == "plot":
        made = plot_folder(args.folder, args.dest)
        print(json.dumps({"pdfs": made}, indent=2))
        return 0 if made else 1
    if args.command == "fix-layers":
        print(json.dumps(fix_layers(args.source, args.dest), indent=2))
        return 0
    if args.command == "ifc-qto":
        report = write_ifc_csv(args.ifc, args.csv)
        print(json.dumps({"products": report["products"], "types": len(report["by_type"])}, indent=2))
        return 0
    rows = quantity_rows()
    print(json.dumps(rows, indent=2))
    if args.csv:
        write_quantities_csv(args.csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
