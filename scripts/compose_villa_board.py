"""01 board with a two-row drawing band so each figure fills its slot."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from compose_poster import GREEN, NAVY, PAPER, WHITE, checks, facts, fit, font, image_panel, swatches, table


def build():
    from cadplatform.villa_v2 import OPENINGS, gross_areas

    v = ROOT / "projects/01-luxury-villa/output"
    views = v / "presentation/views"
    board = v / "presentation/board"
    areas = gross_areas()
    rows = [(m, f"{w:.2f} x {h:.2f}", k, where.split(",")[0][:16]) for m, k, w, h, where, _s in OPENINGS]
    image = Image.new("RGB", (3000, 2000), PAPER)
    draw = ImageDraw.Draw(image)
    hero = (16, 16, 1480, 1040)
    image.paste(fit(views / "v4-hero.png", (hero[2] - hero[0], hero[3] - hero[1])), (hero[0], hero[1]))
    draw.rectangle((1488, 16, 2984, 168), fill=NAVY)
    draw.text((1510, 24), "01", font=font(22, True), fill=(196, 161, 90))
    draw.text((1510, 52), "Lantern Court House", font=font(36, True), fill=WHITE)
    draw.text((1510, 108), "Three volumes · study, not a commission", font=font(16), fill=(220, 214, 200))
    facts(draw, 1510, 180, [
        ("Storeys", "2"),
        ("Gross plates", f"{areas['gross_m2']} m²"),
        ("Cantilever", "2.2 m south"),
        ("Wing", f"{areas['wing_m2']} m²"),
    ])
    swatches(draw, 2140, 180, [((230, 222, 206), "Plaster"), ((176, 122, 74), "Timber"), ((140, 186, 204), "Glass"), ((120, 116, 110), "Stone")])
    image_panel(image, (1488, 360, 2984, 620), views / "v4-living.png", "Living · Sofa 02", cover=True)
    image_panel(image, (1488, 632, 2228, 1040), views / "v4-stair.png", "Stair · rail", cover=True)
    image_panel(image, (2240, 632, 2984, 1040), views / "v4-bed.png", "Bedroom · 24 mm", cover=True)
    slots = [
        ("Ground floor 1:100", board / "plan-gf.png"),
        ("First floor 1:100", board / "plan-ff.png"),
        ("South elevation", board / "elev-south.png"),
        ("Section", board / "section.png"),
    ]
    gap = 12
    width = (3000 - 32 - gap * 3) // 4
    y0, y1 = 1056, 1510
    for index, (title, path) in enumerate(slots):
        x0 = 16 + index * (width + gap)
        image_panel(image, (x0, y0, x0 + width, y1), path, title, cover=False)
    image_panel(image, (16, 1522, 980, 1984), views / "v4-axon.png", "Axonometric")
    table(image, (992, 1522, 2100, 1984), "Doors and windows", ["Mark", "Size m", "Kind", "Where"], rows)
    checks(image, (2112, 1522, 2984, 1984), "From the model", [
        f"Gross plates {areas['gross_m2']} m²",
        "Main 192 · wing 63 · upper 112",
        "Two bedrooms, bath, balcony",
        "Cantilever 2.2 m south",
        "Wing roof at 2.90 m",
        "Room areas are inner rectangles",
        "Sofa 02, authored bed",
        "Lawn is a node scatter",
        "V-101–V-401 are AC1032",
        "Not for construction",
    ])
    dest = v / "board.png"
    image.save(dest, "PNG")
    image.save(v / "board.pdf", "PDF", resolution=120)
    image.resize((1600, 1067), Image.Resampling.LANCZOS).save(dest.with_suffix(".webp"), "WEBP", quality=68, method=4)
    print("board", dest, dest.stat().st_size)


if __name__ == "__main__":
    build()
