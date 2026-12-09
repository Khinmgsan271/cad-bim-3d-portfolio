#!/usr/bin/env python3
"""Convert DXF drawings to AutoCAD 2018 DWG and read each one back.

ODA File Converter is required. LibreDWG 0.13.3 can only encode up to R2000
and does not round-trip these sheets, so it is not used for the published files.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import ezdxf
from ezdxf.addons import odafc

ROOT = Path(__file__).resolve().parents[1]
ODA = Path("/usr/bin/ODAFileConverter")


def _counts(doc) -> dict:
    return dict(Counter(entity.dxftype() for entity in doc.modelspace()))


def convert_dwg(dxf_paths: list[Path], dest_dir: Path | None = None) -> list[dict]:
    if not ODA.is_file():
        raise SystemExit(f"ODA File Converter is not installed at {ODA}")
    ezdxf.options.set("odafc-addon", "unix_exec_path", str(ODA))
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "in"
        out = Path(tmp) / "out"
        src.mkdir()
        out.mkdir()
        for dxf in dxf_paths:
            shutil.copy2(dxf, src / dxf.name)
        subprocess.run(
            [
                "xvfb-run",
                "-a",
                str(ODA),
                str(src),
                str(out),
                "ACAD2018",
                "DWG",
                "0",
                "1",
                "*.dxf",
            ],
            check=True,
        )
        for dxf in dxf_paths:
            dwg_tmp = out / (dxf.stem + ".dwg")
            if not dwg_tmp.exists():
                raise SystemExit(f"ODA did not write {dxf.name}")
            target = (dest_dir / dwg_tmp.name) if dest_dir else dxf.with_suffix(".dwg")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dwg_tmp, target)
            header = target.read_bytes()[:6]
            if header != b"AC1032":
                raise SystemExit(f"{target.name} header is {header!r}, expected AC1032")
            source = ezdxf.readfile(dxf)
            opened = odafc.readfile(str(target))
            audit = opened.audit()
            source_counts = _counts(source)
            opened_counts = _counts(opened)
            if source_counts != opened_counts:
                raise SystemExit(
                    f"{target.name} entity counts differ: {source_counts} vs {opened_counts}"
                )
            if audit.errors:
                raise SystemExit(f"{target.name} failed audit: {audit.errors[:3]}")
            rows.append(
                {
                    "dxf": str(dxf.relative_to(ROOT)),
                    "dwg": str(target.relative_to(ROOT)),
                    "header": "AC1032",
                    "oda_version_argument": "ACAD2018",
                    "source_version": source.dxfversion,
                    "roundtrip_version": opened.dxfversion,
                    "entities": source_counts,
                    "audit_errors": len(audit.errors),
                }
            )
    return rows


def main() -> None:
    villa = ROOT / "projects" / "01-luxury-villa" / "output"
    dxfs = [villa / "LanternCourtHouse-model.dxf", *sorted((villa / "sheets").glob("*.dxf"))]
    rows = convert_dwg(dxfs)
    report = {
        "converter": "ODA File Converter 27.10 (ODAFileConverter)",
        "output": "AutoCAD 2018 DWG (AC1032)",
        "verification": "ezdxf odafc.readfile, modelspace entity counts match the DXF, audit errors 0",
        "not_used": "LibreDWG 0.13.3 encodes only through R2000 and did not round-trip these sheets",
        "files": rows,
    }
    path = villa / "dwg-qa.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} DWG files, report {path}")


if __name__ == "__main__":
    main()
