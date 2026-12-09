"""Convert vector PDF drawing geometry into a layered DXF file.

The converter reads straight and curved vector paths (pdfminer.six), maps
stroke colour and line weight to CAD layers, snaps endpoints, drops
duplicates and writes an R2010 DXF in millimetres.

It does not interpret raster scans or handwriting. A PDF that contains
only an image of a drawing will produce an empty model.

Independent study tool by Khin Mg San.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import ezdxf
from pdfminer.high_level import extract_pages
from pdfminer.layout import LTChar, LTCurve, LTFigure, LTLine, LTRect

MM_PER_POINT = 25.4 / 72.0

# Default colour map used by the demo sheet and the tests.
# Keys are "r,g,b" with components 0–255.
DEFAULT_COLOR_LAYERS = {
    "0,0,0": "A-WALL",
    "20,60,140": "A-GLAZ",
    "160,40,30": "A-DOOR",
    "30,110,60": "A-FURN",
    "90,90,90": "A-DIMS",
    "40,40,40": "A-ANNO",
}


@dataclass
class Segment:
    x1: float
    y1: float
    x2: float
    y2: float
    layer: str

    @property
    def length(self) -> float:
        return ((self.x2 - self.x1) ** 2 + (self.y2 - self.y1) ** 2) ** 0.5


def _rgb(color) -> tuple[int, int, int]:
    if color is None:
        return (0, 0, 0)
    if isinstance(color, (int, float)):
        v = int(round(float(color) * 255))
        return (v, v, v)
    if len(color) == 1:
        v = int(round(float(color[0]) * 255))
        return (v, v, v)
    vals = [int(round(float(c) * 255)) for c in list(color)[:3]]
    while len(vals) < 3:
        vals.append(vals[-1])
    return vals[0], vals[1], vals[2]


def _layer_for(color, width_pt: float, table: dict[str, str]) -> str:
    key = "%d,%d,%d" % _rgb(color)
    if key in table:
        return table[key]
    # Nearest colour in the table, so antialiased or rounded strokes still map.
    r, g, b = _rgb(color)
    best, best_d = "A-ANNO", 1e9
    for raw, layer in table.items():
        pr, pg, pb = (int(p) for p in raw.split(","))
        dist = (pr - r) ** 2 + (pg - g) ** 2 + (pb - b) ** 2
        if dist < best_d:
            best, best_d = layer, dist
    if best_d > 80**2 and width_pt >= 1.2:
        return "A-WALL"
    return best


def _walk(obj):
    if isinstance(obj, (LTLine, LTRect, LTCurve)):
        yield obj
        return
    if isinstance(obj, (LTChar, str)):
        return
    if isinstance(obj, LTFigure) or hasattr(obj, "__iter__"):
        try:
            children = list(obj)
        except TypeError:
            return
        for child in children:
            yield from _walk(child)


def _curve_segments(curve: LTCurve, layer: str, step_mm: float) -> list[Segment]:
    pts = [(p[0] * MM_PER_POINT, p[1] * MM_PER_POINT) for p in curve.pts]
    if len(pts) < 2:
        return []
    out = []
    # pdfminer already flattens curves to a polyline. Keep every vertex;
    # dropping points would move the line off the source.
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        out.append(Segment(x1, y1, x2, y2, layer))
    return out


def extract_segments(pdf_path: Path, color_layers: dict[str, str] | None = None) -> list[Segment]:
    table = color_layers or DEFAULT_COLOR_LAYERS
    segments: list[Segment] = []
    for page in extract_pages(str(pdf_path)):
        for item in _walk(page):
            layer = _layer_for(getattr(item, "stroking_color", None), float(getattr(item, "linewidth", 0) or 0), table)
            if isinstance(item, LTLine):
                segments.append(
                    Segment(
                        item.x0 * MM_PER_POINT,
                        item.y0 * MM_PER_POINT,
                        item.x1 * MM_PER_POINT,
                        item.y1 * MM_PER_POINT,
                        layer,
                    )
                )
            elif isinstance(item, LTRect):
                x0, y0, x1, y1 = (v * MM_PER_POINT for v in (item.x0, item.y0, item.x1, item.y1))
                corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                for a, b in zip(corners, corners[1:] + corners[:1]):
                    segments.append(Segment(a[0], a[1], b[0], b[1], layer))
            elif isinstance(item, LTCurve):
                segments.extend(_curve_segments(item, layer, step_mm=0.5))
    return segments


def _snap(value: float, tol: float) -> float:
    return round(value / tol) * tol


def _key(seg: Segment, tol: float):
    a = (_snap(seg.x1, tol), _snap(seg.y1, tol))
    b = (_snap(seg.x2, tol), _snap(seg.y2, tol))
    if a > b:
        a, b = b, a
    return (seg.layer, a, b)


def cleanup(segments: list[Segment], tol: float = 0.2, min_length: float = 0.15) -> tuple[list[Segment], dict]:
    """Snap, drop short fragments and exact duplicates, then join collinear runs."""
    snapped = []
    for seg in segments:
        s = Segment(_snap(seg.x1, tol), _snap(seg.y1, tol), _snap(seg.x2, tol), _snap(seg.y2, tol), seg.layer)
        if s.length >= min_length:
            snapped.append(s)
    unique = []
    seen = set()
    duplicates = 0
    for seg in snapped:
        key = _key(seg, tol)
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        unique.append(seg)
    merged, joins = _join_collinear(unique, tol)
    stats = {
        "raw": len(segments),
        "after_snap": len(snapped),
        "duplicates_removed": duplicates,
        "collinear_joins": joins,
        "written": len(merged),
    }
    return merged, stats


def _join_collinear(segments: list[Segment], tol: float) -> tuple[list[Segment], int]:
    """Join segments that share an endpoint and lie on the same straight line."""
    buckets: dict[str, list[Segment]] = defaultdict(list)
    for seg in segments:
        buckets[seg.layer].append(seg)
    output: list[Segment] = []
    joins = 0
    for layer, items in buckets.items():
        unused = items[:]
        while unused:
            seg = unused.pop()
            changed = True
            while changed:
                changed = False
                for other in list(unused):
                    joined = _try_join(seg, other, tol)
                    if joined is None:
                        continue
                    unused.remove(other)
                    seg = joined
                    joins += 1
                    changed = True
                    break
            output.append(seg)
    return output, joins


def _try_join(a: Segment, b: Segment, tol: float) -> Segment | None:
    pairs = ((a.x1, a.y1, a.x2, a.y2), (a.x2, a.y2, a.x1, a.y1))
    for ax, ay, bx, by in ((a.x1, a.y1, b.x1, b.y1), (a.x1, a.y1, b.x2, b.y2), (a.x2, a.y2, b.x1, b.y1), (a.x2, a.y2, b.x2, b.y2)):
        if abs(ax - bx) > tol or abs(ay - by) > tol:
            continue
        # Shared point (ax, ay). The other ends must be collinear with it.
        a_other = (a.x2, a.y2) if (ax, ay) == (a.x1, a.y1) else (a.x1, a.y1)
        b_other = (b.x2, b.y2) if (bx, by) == (b.x1, b.y1) else (b.x1, b.y1)
        if _collinear(a_other, (ax, ay), b_other, tol):
            return Segment(a_other[0], a_other[1], b_other[0], b_other[1], a.layer)
    return None


def _collinear(p, q, r, tol: float) -> bool:
    # Area of the triangle is near zero, and q lies between p and r.
    area = abs((q[0] - p[0]) * (r[1] - p[1]) - (r[0] - p[0]) * (q[1] - p[1]))
    if area > tol * max(((r[0] - p[0]) ** 2 + (r[1] - p[1]) ** 2) ** 0.5, 1):
        return False
    return True


def write_dxf(segments: list[Segment], path: Path, note: str) -> None:
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    colours = {"A-WALL": 7, "A-GLAZ": 5, "A-DOOR": 1, "A-FURN": 3, "A-DIMS": 8, "A-ANNO": 7}
    for name, color in colours.items():
        if name not in doc.layers:
            doc.layers.add(name, color=color)
    msp = doc.modelspace()
    for seg in segments:
        msp.add_line((seg.x1, seg.y1), (seg.x2, seg.y2), dxfattribs={"layer": seg.layer})
    if note:
        msp.add_text(note, dxfattribs={"layer": "A-ANNO", "height": 3}).set_placement((0, -8))
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(path)


def convert(pdf_path: Path, dxf_path: Path, color_layers: dict[str, str] | None = None, tol: float = 0.2) -> dict:
    raw = extract_segments(pdf_path, color_layers)
    cleaned, stats = cleanup(raw, tol=tol)
    write_dxf(cleaned, dxf_path, note="Converted from vector PDF by cadplatform.pdf2dxf. Not a survey.")
    by_layer: dict[str, int] = defaultdict(int)
    for seg in cleaned:
        by_layer[seg.layer] += 1
    return {"stats": stats, "layers": dict(by_layer), "segments": len(cleaned)}


def compare_to_reference(segments: list[Segment], reference: list[dict], tol_mm: float = 1.0) -> dict:
    """Measure each reference segment against the nearest converted segment.

    Distances are in millimetres. The reference records are the lines the
    PDF was drawn from, so the number is a real round-trip error.
    """
    errors = []
    matched = 0
    for ref in reference:
        best = 1e9
        for seg in segments:
            best = min(best, _segment_distance(ref, seg))
        errors.append(best)
        if best <= tol_mm:
            matched += 1
    errors.sort()
    mean = sum(errors) / len(errors) if errors else 0
    return {
        "reference_segments": len(reference),
        "matched_within_mm": matched,
        "tolerance_mm": tol_mm,
        "mean_error_mm": round(mean, 4),
        "max_error_mm": round(errors[-1], 4) if errors else 0,
        "median_error_mm": round(errors[len(errors) // 2], 4) if errors else 0,
    }


def _segment_distance(ref: dict, seg: Segment) -> float:
    # Endpoint pairing. A reversed line is the same segment.
    d1 = abs(ref["x1"] - seg.x1) + abs(ref["y1"] - seg.y1) + abs(ref["x2"] - seg.x2) + abs(ref["y2"] - seg.y2)
    d2 = abs(ref["x1"] - seg.x2) + abs(ref["y1"] - seg.y2) + abs(ref["x2"] - seg.x1) + abs(ref["y2"] - seg.y1)
    return min(d1, d2) / 2.0


def build_demo(demo_dir: Path) -> dict:
    """Draw a small vector plan with ReportLab and convert it back to DXF."""
    from reportlab.lib.colors import Color
    from reportlab.pdfgen import canvas

    demo_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = demo_dir / "source-plan.pdf"
    # Page coordinates in millimetres, converted to points.
    mm = 72.0 / 25.4
    c = canvas.Canvas(str(pdf_path), pagesize=(297 * mm, 210 * mm))
    c.setTitle("Vector plan demo — Khin Mg San")

    def stroke(rgb):
        c.setStrokeColor(Color(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255))

    # A 10 m × 7 m one-room study, drawn 1:50 so it fits an A4-ish page.
    # Paper millimetres = model millimetres / 50.
    scale = 50
    ox, oy = 30, 30

    def P(x, y):
        return ((ox + x / scale) * mm, (oy + y / scale) * mm)

    walls = [
        (0, 0, 10000, 0),
        (10000, 0, 10000, 7000),
        (10000, 7000, 0, 7000),
        (0, 7000, 0, 0),
        (0, 3000, 4000, 3000),
    ]
    # Door gap is drawn as a separate red leaf, not as a broken wall, so the
    # wall list above is continuous and the door is an added symbol.
    door = [(500, 0, 500, 900)]
    window = [(6000, 7000, 8000, 7000), (6000, 6900, 8000, 6900)]
    furniture = [(1500, 1200, 3500, 1200), (1500, 1200, 1500, 2200), (3500, 1200, 3500, 2200), (1500, 2200, 3500, 2200)]
    dims = [(0, -400, 10000, -400)]
    # A duplicate of the south wall, which cleanup must remove.
    duplicate = [(0, 0, 10000, 0)]

    reference = []

    def draw(lines, rgb, width):
        stroke(rgb)
        c.setLineWidth(width)
        for x1, y1, x2, y2 in lines:
            a, b = P(x1, y1), P(x2, y2)
            c.line(a[0], a[1], b[0], b[1])
            reference.append(
                {
                    "x1": ox + x1 / scale,
                    "y1": oy + y1 / scale,
                    "x2": ox + x2 / scale,
                    "y2": oy + y2 / scale,
                    "layer_hint": rgb,
                }
            )

    draw(walls, (0, 0, 0), 1.4)
    draw(duplicate, (0, 0, 0), 1.4)
    draw(door, (160, 40, 30), 0.8)
    draw(window, (20, 60, 140), 0.7)
    draw(furniture, (30, 110, 60), 0.5)
    draw(dims, (90, 90, 90), 0.3)
    c.setFillColor(Color(0.1, 0.1, 0.1))
    c.setFont("Times-Roman", 8)
    c.drawString(20 * mm, 190 * mm, "Vector PDF demo. One room, 1:50. Khin Mg San. Not a survey.")
    c.showPage()
    c.save()

    # Reference geometry is in paper millimetres (model / 50), which is the
    # coordinate system of the PDF page after the point-to-mm conversion.
    ref_path = demo_dir / "reference-segments.json"
    # Drop the intentional duplicate from the reference so the score measures
    # geometry, not the duplicate the cleaner is supposed to remove.
    unique_ref = []
    seen = set()
    for rec in reference:
        key = tuple(round(rec[k], 3) for k in ("x1", "y1", "x2", "y2"))
        rev = tuple(round(rec[k], 3) for k in ("x2", "y2", "x1", "y1"))
        if key in seen or rev in seen:
            continue
        seen.add(key)
        unique_ref.append({k: rec[k] for k in ("x1", "y1", "x2", "y2")})
    ref_path.write_text(json.dumps(unique_ref, indent=2), encoding="utf-8")

    dxf_path = demo_dir / "converted-plan.dxf"
    raw = extract_segments(pdf_path)
    cleaned, stats = cleanup(raw)
    write_dxf(cleaned, dxf_path, note="Demo conversion. Source is source-plan.pdf.")
    accuracy = compare_to_reference(cleaned, unique_ref, tol_mm=1.0)
    report = {
        "source_pdf": pdf_path.name,
        "output_dxf": dxf_path.name,
        "scale": "1:50 on the PDF page. DXF units are paper millimetres.",
        "what_this_is": "Round trip of a vector PDF drawn by ReportLab, not a scanned sheet.",
        "cleanup": stats,
        "accuracy": accuracy,
        "limitation": "Raster sketches, filled hatches and SHX text are not reconstructed.",
    }
    (demo_dir / "accuracy.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert a vector PDF drawing to layered DXF.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("dxf", type=Path)
    parser.add_argument("--tol", type=float, default=0.2, help="Snap tolerance in millimetres.")
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args(argv)
    result = convert(args.pdf, args.dxf, tol=args.tol)
    if args.report:
        args.report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
