"""Small CAD checks used by project 15.

    python -m cadplatform.cli audit drawing.dxf
    python -m cadplatform.cli quantities
"""

from __future__ import annotations

import argparse
import json
import sys

import ezdxf

from cadplatform.study_house import quantity_summary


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cadplatform")
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit")
    audit.add_argument("dxf")
    sub.add_parser("quantities")
    args = parser.parse_args(argv)
    if args.command == "audit":
        print(json.dumps(audit_file(args.dxf), indent=2))
    else:
        summary = quantity_summary()
        print(json.dumps({"gfa_enclosed_m2": summary["gfa_enclosed_m2"], "doors": summary["doors"], "windows": summary["windows"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
