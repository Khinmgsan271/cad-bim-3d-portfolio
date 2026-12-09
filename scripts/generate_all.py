#!/usr/bin/env python3
"""Regenerate the published portfolio files. Heavy BIM/CAD projects are later issues."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cadplatform.bim import generate as generate_bim
from cadplatform.concept import generate_concepts
from cadplatform.later import generate_later
from cadplatform.more_sheets import generate as generate_more_sheets
from cadplatform.cvdoc import write_cv
from cadplatform.pdf2dxf import build_demo
from cadplatform.phone import write_outputs
from cadplatform.villa import generate
from cadplatform.villa_v2 import write as write_villa_v2


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root to write into.")
    parser.add_argument("--png", action="store_true", default=True)
    parser.add_argument("--no-png", action="store_true")
    args = parser.parse_args()
    root = args.root
    png = not args.no_png
    generate(root / "projects" / "01-luxury-villa" / "output", png=png)
    write_villa_v2(root / "projects" / "01-luxury-villa" / "output" / "villa-v2")
    generate_concepts(root)
    generate_later(root)
    build_demo(root / "projects" / "04-pdf-to-dxf" / "demo")
    generate_bim(root / "projects" / "07-federated-bim" / "output")
    write_outputs(root / "projects" / "09-smartphone" / "output")
    write_cv(root / "site" / "cv" / "Khin-Mg-San-CV.pdf")
    extra = generate_more_sheets(root)
    print("extra sheets", len(extra))
    print("generated under", root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
