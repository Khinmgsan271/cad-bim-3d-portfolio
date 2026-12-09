#!/usr/bin/env python3
"""Presentation boards from the real sheet plots and the Eevee stills."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import ezdxf
import matplotlib.pyplot as plt
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from PIL import Image, ImageDraw, ImageFont

from cadplatform.dxfutil import PLOT_CONFIG, SHEET_H, SHEET_W

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

NAVY = (14, 28, 54)
WHITE = (255, 255, 255)
INK = (28, 32, 38)
MUTED = (92, 98, 110)
PAPER = (236, 238, 242)
RULE = (186, 196, 210)
GOLD = (184, 138, 42)


def plot_sheet(dxf: Path, dest: Path, dpi: int = 130) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    doc = ezdxf.readfile(dxf)
    fig = plt.figure(figsize=(SHEET_W / 25.4, SHEET_H / 25.4))
    ax = fig.add_axes((0, 0, 1, 1))
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=PLOT_CONFIG).draw_layout(
        doc.modelspace(), finalize=True
    )
    fig.savefig(dest, dpi=dpi)
    plt.close(fig)


def font(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size)


def wrap(draw, text, face, width):
    lines = []
    current = ""
    for word in text.split():
        trial = (current + " " + word).strip()
        if draw.textlength(trial, font=face) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def fit(path: Path, size):
    image = Image.open(path).convert("RGB")
    scale = min(size[0] / image.width, size[1] / image.height)
    resized = image.resize((max(1, int(image.width * scale)), max(1, int(image.height * scale))), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", size, WHITE)
    canvas.paste(resized, ((size[0] - resized.width) // 2, (size[1] - resized.height) // 2))
    return canvas


def panel(base, box, caption):
    """White panel with a gold index mark and the caption as a header."""
    draw = ImageDraw.Draw(base)
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=WHITE, outline=NAVY, width=2)
    head = 34 if caption else 0
    if caption:
        draw.rectangle((x0 + 2, y0 + 2, x1 - 2, y0 + head), fill=(247, 245, 240))
        draw.rectangle((x0 + 10, y0 + 9, x0 + 24, y0 + 23), fill=GOLD)
        draw.text((x0 + 32, y0 + 7), caption, font=font(15, True), fill=NAVY)
    return (x0 + 8, y0 + 8 + head, x1 - 8, y1 - 8)


def paint_image(base, box, path, caption):
    frame = panel(base, box, caption)
    image = fit(Path(path), (frame[2] - frame[0], frame[3] - frame[1]))
    base.paste(image, (frame[0], frame[1]))


def paint_pair(base, box, left, right, caption):
    frame = panel(base, box, caption)
    gap = 8
    width = (frame[2] - frame[0] - gap) // 2
    height = frame[3] - frame[1]
    base.paste(fit(Path(left), (width, height)), (frame[0], frame[1]))
    base.paste(fit(Path(right), (width, height)), (frame[0] + width + gap, frame[1]))


def paint_table(base, box, caption, headers, rows):
    frame = panel(base, box, caption)
    draw = ImageDraw.Draw(base)
    face = font(13)
    bold = font(13, True)
    x0, y0, x1, y1 = frame
    widths = []
    usable = x1 - x0
    for index, header in enumerate(headers):
        longest = draw.textlength(header, font=bold)
        for row in rows:
            longest = max(longest, draw.textlength(str(row[index]), font=face))
        widths.append(longest + 14)
    scale = min(1.0, usable / max(sum(widths), 1))
    widths = [int(w * scale) for w in widths]
    y = y0
    for col, header in enumerate(headers):
        x = x0 + sum(widths[:col])
        draw.text((x, y), header, font=bold, fill=NAVY)
    y += 20
    draw.line((x0, y, x0 + sum(widths), y), fill=GOLD, width=2)
    y += 4
    for row in rows:
        if y + 16 > y1:
            draw.text((x0, y), "Full table is on the sheet.", font=face, fill=MUTED)
            break
        for col, value in enumerate(row):
            x = x0 + sum(widths[:col])
            draw.text((x, y), str(value), font=face, fill=INK)
        y += 16


def paint_summary(base, box, lines):
    frame = panel(base, box, "Project summary")
    draw = ImageDraw.Draw(base)
    face = font(16)
    y = frame[1] + 8
    for line in lines:
        for wrapped in wrap(draw, line, face, frame[2] - frame[0] - 8):
            draw.text((frame[0] + 4, y), wrapped, font=face, fill=INK)
            y += 22


def paint_title(base, meta):
    draw = ImageDraw.Draw(base)
    draw.rectangle((16, 16, 604, 1984), fill=NAVY)
    x = 40
    y = 48
    draw.text((x, y), "PROJECT", font=font(18), fill=(168, 186, 214))
    y += 28
    draw.text((x, y), meta["number"], font=font(72, True), fill=WHITE)
    y += 84
    for line in wrap(draw, meta["name"], font(32, True), 520):
        draw.text((x, y), line, font=font(32, True), fill=WHITE)
        y += 40
    y += 18
    label = font(14)
    value = font(20)
    for key, text in meta["facts"]:
        draw.text((x, y), key.upper(), font=label, fill=(168, 186, 214))
        y += 20
        for line in wrap(draw, text, value, 520):
            draw.text((x, y), line, font=value, fill=WHITE)
            y += 26
        y += 12
    note = font(15)
    y = 1760
    for line in wrap(draw, meta["note"], note, 520):
        draw.text((x, y), line, font=note, fill=(198, 210, 226))
        y += 20


def compose(meta, cells, dest_png: Path, dest_pdf: Path) -> None:
    board = Image.new("RGB", (3000, 2000), PAPER)
    paint_title(board, meta)
    content_x = 624
    content_w = 3000 - content_x - 16
    gap = 12
    top_h = 1028
    side_w = 700
    hero = (content_x, 16, content_x + content_w - side_w - gap, 16 + top_h)
    side_x = hero[2] + gap
    inner_h = (top_h - 2 * gap) // 3
    paint_image(board, hero, cells["hero"], cells["hero_caption"])
    for index, (path, caption) in enumerate(cells["interiors"]):
        y0 = 16 + index * (inner_h + gap)
        paint_image(board, (side_x, y0, content_x + content_w, y0 + inner_h), path, caption)
    row_y = 16 + top_h + gap
    row_h = 440
    col_w = (content_w - 3 * gap) // 4
    cols = []
    for index in range(4):
        x0 = content_x + index * (col_w + gap)
        cols.append((x0, row_y, x0 + col_w, row_y + row_h))
    paint_pair(board, cols[0], cells["plan_a"], cells["plan_b"], cells["plan_caption"])
    paint_image(board, cols[1], cells["elevation"], cells["elevation_caption"])
    paint_image(board, cols[2], cells["section"], cells["section_caption"])
    paint_pair(board, cols[3], cells["site"], cells["roof"], cells["site_caption"])
    bot_y = row_y + row_h + gap
    bot_h = 2000 - 16 - bot_y
    bots = []
    for index in range(4):
        x0 = content_x + index * (col_w + gap)
        bots.append((x0, bot_y, x0 + col_w, bot_y + bot_h))
    if cells.get("door_rows"):
        paint_table(board, bots[0], cells["door_caption"], cells["door_headers"], cells["door_rows"])
        paint_table(board, bots[1], cells["window_caption"], cells["window_headers"], cells["window_rows"])
    else:
        paint_image(board, bots[0], cells["iso"], cells["iso_caption"])
        paint_image(board, bots[1], cells["discipline"], cells["discipline_caption"])
    paint_pair(board, bots[2], cells["wall"], cells["stair"], cells["detail_caption"])
    paint_summary(board, bots[3], cells["summary"])
    dest_png.parent.mkdir(parents=True, exist_ok=True)
    board.save(dest_png, "PNG")
    board.save(dest_pdf, "PDF", resolution=150.0)
    def portable(value):
        if isinstance(value, dict):
            return {key: portable(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [portable(item) for item in value]
        text = str(value)
        try:
            return str(Path(text).resolve().relative_to(ROOT))
        except (ValueError, OSError):
            return text

    record = {"png": dest_png.name, "pdf": dest_pdf.name, "size": [3000, 2000], "sources": portable(cells)}
    dest_png.with_name("board.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print("board", dest_png, board.size)


def _paint_cell(base, box, cell):
    caption = cell.get("caption", "")
    if cell.get("image") and cell.get("image_b"):
        paint_pair(base, box, cell["image"], cell["image_b"], caption)
    elif cell.get("image"):
        paint_image(base, box, cell["image"], caption)
    elif cell.get("headers"):
        paint_table(base, box, caption, cell["headers"], cell["rows"])
    else:
        paint_summary(base, box, cell.get("lines", []))


def compose_grid(meta, rows, dest_png: Path, dest_pdf: Path) -> None:
    """Left navy title, then a grid of labelled panels. Row 0 is the hero row."""
    board = Image.new("RGB", (3000, 2000), PAPER)
    paint_title(board, meta)
    content_x = 624
    content_w = 3000 - content_x - 16
    gap = 12
    top = 16
    bottom = 1984
    weights = [1.35] + [1.0] * (len(rows) - 1)
    total = sum(weights)
    usable = bottom - top - gap * (len(rows) - 1)
    y = top
    for row, weight in zip(rows, weights):
        height = int(usable * weight / total)
        width = (content_w - gap * (len(row) - 1)) // max(len(row), 1)
        for index, cell in enumerate(row):
            x0 = content_x + index * (width + gap)
            _paint_cell(board, (x0, y, x0 + width, y + height), cell)
        y += height + gap
    dest_png.parent.mkdir(parents=True, exist_ok=True)
    board.save(dest_png, "PNG")
    board.save(dest_pdf, "PDF", resolution=150.0)
    print("board", dest_png, board.size)


def villa_sheets(root: Path) -> dict[str, Path]:
    sheets = root / "projects" / "01-luxury-villa" / "output" / "sheets"
    dest = root / "projects" / "01-luxury-villa" / "output" / "presentation" / "sheets"
    made = {}
    for number in ("A-100", "A-101", "A-102", "A-103", "A-201", "A-301", "A-501", "A-502"):
        target = dest / f"{number}.png"
        plot_sheet(sheets / f"{number}.dxf", target)
        made[number] = target
        print("sheet", number, Image.open(target).size)
    return made


if __name__ == "__main__":
    raise SystemExit("use the functions from the packaging step")
