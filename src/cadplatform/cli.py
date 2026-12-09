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
    rows = quantity_rows()
    print(json.dumps(rows, indent=2))
    if args.csv:
        write_quantities_csv(args.csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
