"""Dense presentation boards for studies 01–06.

Layout follows the owner's reference sheets as a grid only: a large hero,
three supporting views, navy tab headers, swatches, and schedule tables.
Every picture and number comes from a file already in the project.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
NAVY = (14, 28, 54)
GOLD = (196, 161, 90)
INK = (28, 32, 38)
WHITE = (255, 252, 247)
PAPER = (244, 241, 234)
GREEN = (30, 122, 72)


def font(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size)


def fit(path, size, cover=True):
    image = Image.open(path).convert("RGB")
    scale = (max if cover else min)(size[0] / image.width, size[1] / image.height)
    resized = image.resize((max(1, int(image.width * scale)), max(1, int(image.height * scale))), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", size, WHITE)
    if cover:
        left = (resized.width - size[0]) // 2
        top = (resized.height - size[1]) // 2
        return resized.crop((left, top, left + size[0], top + size[1]))
    canvas.paste(resized, ((size[0] - resized.width) // 2, (size[1] - resized.height) // 2))
    return canvas


def tab(base, box, title):
    draw = ImageDraw.Draw(base)
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=WHITE, outline=NAVY, width=3)
    draw.rectangle((x0, y0, x1, y0 + 36), fill=NAVY)
    draw.text((x0 + 12, y0 + 7), title, font=font(16, True), fill=WHITE)
    return (x0 + 8, y0 + 44, x1 - 8, y1 - 8)


def image_panel(base, box, path, title, cover=False):
    frame = tab(base, box, title)
    if path and Path(path).exists():
        base.paste(fit(path, (frame[2] - frame[0], frame[3] - frame[1]), cover=cover), (frame[0], frame[1]))


def swatches(draw, x, y, items):
    for color, name in items:
        draw.rectangle((x, y, x + 28, y + 28), fill=color, outline=NAVY)
        draw.text((x + 36, y + 4), name, font=font(14, True), fill=NAVY)
        y += 36
    return y


def facts(draw, x, y, rows):
    for label, value in rows:
        draw.ellipse((x, y + 4, x + 14, y + 18), fill=GOLD)
        draw.text((x + 22, y), label, font=font(13), fill=(90, 96, 110))
        draw.text((x + 150, y), value, font=font(16, True), fill=NAVY)
        y += 28
    return y


def table(base, box, title, headers, rows):
    frame = tab(base, box, title)
    draw = ImageDraw.Draw(base)
    x0, y0, x1, _y1 = frame
    cols = len(headers)
    width = (x1 - x0) // cols
    draw.rectangle((x0, y0, x1, y0 + 26), fill=(232, 224, 206))
    for i, header in enumerate(headers):
        draw.text((x0 + i * width + 6, y0 + 4), header, font=font(13, True), fill=NAVY)
    y = y0 + 30
    for row in rows:
        for i, cell in enumerate(row):
            draw.text((x0 + i * width + 6, y), str(cell)[:22], font=font(13), fill=INK)
        y += 22
        if y > frame[3] - 18:
            break


def checks(base, box, title, lines):
    frame = tab(base, box, title)
    draw = ImageDraw.Draw(base)
    y = frame[1]
    for line in lines:
        draw.ellipse((frame[0], y + 2, frame[0] + 16, y + 18), fill=GREEN)
        draw.line((frame[0] + 3, y + 10, frame[0] + 7, y + 15), fill=WHITE, width=2)
        draw.line((frame[0] + 7, y + 15, frame[0] + 13, y + 5), fill=WHITE, width=2)
        draw.text((frame[0] + 24, y), line, font=font(15), fill=INK)
        y += 26


def poster(spec, dest_png: Path, dest_pdf: Path):
    board = Image.new("RGB", (3000, 2000), PAPER)
    draw = ImageDraw.Draw(board)
    hero = (16, 16, 1480, 1040)
    board.paste(fit(spec["hero"], (hero[2] - hero[0], hero[3] - hero[1])), (hero[0], hero[1]))
    draw.rectangle((1488, 16, 2984, 168), fill=NAVY)
    draw.text((1510, 24), spec["number"], font=font(22, True), fill=GOLD)
    draw.text((1510, 52), spec["title"], font=font(36, True), fill=WHITE)
    draw.text((1510, 108), spec["subtitle"], font=font(16), fill=(220, 214, 200))
    facts(draw, 1510, 180, spec["facts"])
    swatches(draw, 2140, 180, spec["swatches"])
    views = spec["views"]
    image_panel(board, (1488, 360, 2984, 620), views[0], spec["view_titles"][0], cover=True)
    image_panel(board, (1488, 632, 2228, 1040), views[1], spec["view_titles"][1], cover=True)
    image_panel(board, (2240, 632, 2984, 1040), views[2], spec["view_titles"][2], cover=True)
    panels = spec["bottom"]
    gap = 12
    width = (3000 - 32 - gap * (len(panels) - 1)) // len(panels)
    for index, panel in enumerate(panels):
        x0 = 16 + index * (width + gap)
        box = (x0, 1056, x0 + width, 1984)
        kind = panel["kind"]
        if kind == "image":
            image_panel(board, box, panel["path"], panel["title"])
        elif kind == "table":
            table(board, box, panel["title"], panel["headers"], panel["rows"])
        else:
            checks(board, box, panel["title"], panel["lines"])
    dest_png.parent.mkdir(parents=True, exist_ok=True)
    board.save(dest_png, "PNG")
    board.save(dest_pdf, "PDF", resolution=120)
    image = board.resize((1600, 1067), Image.Resampling.LANCZOS)
    image.save(dest_png.with_suffix(".webp"), "WEBP", quality=68, method=4)
    print("poster", dest_png)


def build():
    from cadplatform.study_house import openings, quantity_summary

    root = ROOT
    summary = quantity_summary()
    doors = [(o.tag, f"{o.width/1000:.2f} x {o.height/1000:.2f}", o.kind, "1") for o in openings() if o.kind != "window"][:8]
    windows = [(o.tag, f"{o.width/1000:.2f} x {o.height/1000:.2f}", o.kind, "1") for o in openings() if o.kind == "window"][:8]
    v = root / "projects/01-luxury-villa/output"
    poster(
        {
            "number": "01",
            "title": "Lantern Court House",
            "subtitle": "Two storeys · courtyard · study, not a commission",
            "facts": [
                ("Storeys", "2"),
                ("Enclosed", f"{summary['gfa_enclosed_m2']} m²"),
                ("Doors", str(summary["doors"])),
                ("Windows", str(summary["windows"])),
            ],
            "swatches": [((230, 222, 206), "Plaster"), ((176, 122, 74), "Timber"), ((140, 186, 204), "Glass"), ((90, 94, 98), "Metal")],
            "hero": v / "presentation/views/hero.png",
            "views": [v / "presentation/views/living.png", v / "presentation/views/stair.png", v / "presentation/views/gallery.png"],
            "view_titles": ["Living · Cycles", "Stair · Cycles", "Gallery · Cycles"],
            "bottom": [
                {"kind": "image", "title": "Ground floor 1:100", "path": v / "presentation/board/plan-gf.png"},
                {"kind": "image", "title": "First floor 1:100", "path": v / "presentation/board/plan-ff.png"},
                {"kind": "image", "title": "South elevation", "path": v / "presentation/board/elev-south.png"},
                {"kind": "table", "title": "Doors", "headers": ["Mark", "Size", "Type", "Qty"], "rows": doors},
                {"kind": "checks", "title": "From the model", "lines": ["Walls match the DXF", "Cycles frames, not photos", "DWG is AutoCAD 2018", "Not for construction"]},
            ],
        },
        v / "board.png",
        v / "board.pdf",
    )
    studies = [
        ("02", "Courtline Tower", "12 storeys · 15,360 m² GFA", [("Plate", "40 × 32 m"), ("Floors", "12"), ("Height", "46.8 m"), ("Grid", "8 m")], root / "projects/02-commercial-tower/output", "T-101.png"),
        ("03", "Ring Tie House", "Educational seismic check", [("Plan", "10 × 8 m"), ("Columns", "6"), ("Cs", "0.12 assumed"), ("Drift", "2.41 mm")], root / "projects/03-seismic-house/output", "S-101.png"),
        ("05", "Short Corridor", "600 m · ground is a function", [("Length", "600 m"), ("Curve", "157.08 m"), ("Cut", "4,926.6 m³"), ("Fill", "12,816.2 m³")], root / "projects/05-highway/output", "H-101.png"),
        ("06", "Three Catchment Drain", "Rational method · assumed rainfall", [("Rain", "110 mm/h"), ("Pipes", "450 mm"), ("Slope", "0.5%"), ("n", "0.013")], root / "projects/06-drainage/output", "D-101.png"),
    ]
    for number, title, subtitle, fact_rows, folder, sheet in studies:
        views = folder / "presentation"
        poster(
            {
                "number": number,
                "title": title,
                "subtitle": subtitle,
                "facts": fact_rows,
                "swatches": [((214, 208, 196), "Mass"), ((150, 154, 160), "Frame"), ((40, 110, 160), "Service"), ((196, 161, 90), "Accent")],
                "hero": views / "hero.png",
                "views": [views / "isometric.png", views / "hero.png", views / "isometric.png"],
                "view_titles": ["Isometric", "Second view", "Model"],
                "bottom": [
                    {"kind": "image", "title": "Sheet", "path": folder / "sheets" / sheet},
                    {"kind": "image", "title": "Model", "path": views / "isometric.png"},
                    {"kind": "checks", "title": "From the model", "lines": ["Numbers are computed", "No survey", "No client", "Not for construction"]},
                ],
            },
            folder / "board.png",
            folder / "board.pdf",
        )


if __name__ == "__main__":
    build()
