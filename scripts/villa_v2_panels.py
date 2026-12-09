"""Landscape plan, elevation and section panels sized to fill the board slots."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, FancyArrow, Polygon, Rectangle

from cadplatform.villa_v2 import ROOMS_FF, ROOMS_GF, _area

OUT = Path("/workspace/projects/01-luxury-villa/output/presentation/board")


def _fig():
    fig, ax = plt.subplots(figsize=(8.4, 5.15), dpi=150)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("#f7f4ee")
    ax.set_facecolor("#f7f4ee")
    return fig, ax


def _save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.03, facecolor="#f7f4ee")
    plt.close(fig)


def poche(ax, box):
    x0, y0, x1, y1 = [v / 1000 for v in box]
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#1c1c1c", ec="#1c1c1c", lw=0.2))


def label(ax, name, box, size=7):
    x0, y0, x1, y1 = [v / 1000 for v in box]
    ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.18, name, ha="center", va="center", fontsize=size, color="#1c2430", fontweight="bold")
    ax.text((x0 + x1) / 2, (y0 + y1) / 2 - 0.28, f"{_area(box):.1f} m²", ha="center", va="center", fontsize=size - 1, color="#3a4250")


def furn(ax, x, y, w, h, color="#8d6b4a"):
    ax.add_patch(Rectangle((x, y), w, h, fc=color, ec="#1c1c1c", lw=0.4))


def north(ax, x, y):
    ax.add_patch(FancyArrow(x, y, 0, 1.3, width=0.18, head_width=0.55, head_length=0.4, fc="#1c2430", ec="#1c2430"))
    ax.text(x, y + 1.9, "N", ha="center", fontsize=8, fontweight="bold", color="#1c2430")


def scalebar(ax, x, y, metres=5):
    ax.plot([x, x + metres], [y, y], color="#1c2430", lw=2)
    ax.plot([x, x], [y - 0.12, y + 0.12], color="#1c2430", lw=1)
    ax.plot([x + metres, x + metres], [y - 0.12, y + 0.12], color="#1c2430", lw=1)
    ax.text(x + metres / 2, y + 0.25, f"{metres:.0f} m", ha="center", fontsize=7, color="#1c2430")


def plan_gf():
    fig, ax = _fig()
    walls = (
        (0, 0, 1800, 200), (2800, 0, 4000, 200), (9000, 0, 10000, 200), (15000, 0, 16000, 200),
        (0, 11800, 16000, 12000), (0, 0, 200, 12000), (15800, 0, 16000, 4000), (15800, 5200, 16000, 12000),
        (200, 7500, 3500, 7700), (4400, 7500, 9000, 7700), (9000, 200, 9200, 3000), (9000, 3900, 9200, 7500),
        (9200, 7500, 11000, 7700), (11900, 7500, 15800, 7700),
        (16000, 3000, 23000, 3200), (16000, 11800, 23000, 12000), (22800, 3200, 23000, 5000),
        (22800, 8600, 23000, 11800), (16000, 3200, 16200, 11800),
    )
    for box in walls:
        poche(ax, box)
    ax.plot([4, 9], [0.1, 0.1], color="#1d4e89", lw=1.4)
    ax.plot([10, 15], [0.1, 0.1], color="#1d4e89", lw=1.4)
    ax.plot([22.9, 22.9], [5.0, 8.6], color="#1d4e89", lw=1.2)
    for hinge, radius in (((1.8, 0.2), 1.0), ((9.0, 3.0), 0.9), ((3.5, 7.5), 0.9), ((11.0, 7.7), 0.9), ((16.0, 4.0), 0.9)):
        ax.add_patch(Arc(hinge, radius * 2, radius * 2, theta1=0, theta2=90, ec="#8a5a2a", lw=0.7))
    furn(ax, 2.2, 2.6, 2.6, 1.1, "#2c3338")
    furn(ax, 2.0, 4.4, 1.0, 1.0, "#5c4636")
    furn(ax, 3.4, 4.6, 1.6, 0.9, "#c4a15a")
    furn(ax, 11.0, 2.4, 2.2, 1.2, "#6e5a48")
    for name, *box in ROOMS_GF:
        label(ax, name, box, 6.5)
    ax.add_patch(Rectangle((-6.4, 2.2), 6.2, 6.0, fill=False, ec="#333", lw=0.8))
    ax.add_patch(Rectangle((-5.0, 3.6), 3.8, 1.7, fc="#2a2e33"))
    ax.add_patch(Circle((-8.2, 1.5), 1.15, fc="#2f6b3a", ec="#14301c", lw=0.3))
    ax.add_patch(Circle((18.5, -1.2), 1.05, fc="#2f6b3a", ec="#14301c", lw=0.3))
    ax.add_patch(Circle((6.0, 14.2), 1.05, fc="#2f6b3a", ec="#14301c", lw=0.3))
    ax.plot([-1, 17], [-6.6, -6.6], color="#1e4d28", lw=4, solid_capstyle="butt")
    ax.add_patch(Rectangle((1.5, -5.2), 6.2, 3.0, fc="#7eb8c9", ec="#1c4a58", lw=0.5))
    ax.annotate("", xy=(16, -1.15), xytext=(0, -1.15), arrowprops=dict(arrowstyle="<->", color="#1c2430", lw=0.6))
    ax.text(8, -1.55, "16.0 m", ha="center", fontsize=7)
    ax.annotate("", xy=(-1.3, 12), xytext=(-1.3, 0), arrowprops=dict(arrowstyle="<->", color="#1c2430", lw=0.6))
    ax.text(-1.7, 6, "12.0 m", ha="center", va="center", rotation=90, fontsize=7)
    north(ax, 21.5, 13.2)
    scalebar(ax, -8, -7.6, 5)
    ax.set_xlim(-9.2, 24.6)
    ax.set_ylim(-8.4, 16.2)
    _save(fig, "plan-gf.png")


def plan_ff():
    fig, ax = _fig()
    ax.add_patch(Rectangle((0, 0), 16, 12, fill=False, ls="--", ec="#9a9a9a", lw=0.7))
    for box in (
        (-200, -2200, 800, -2000), (4800, -2200, 5600, -2000), (10000, -2200, 11000, -2000),
        (-200, 7600, 11000, 7800), (-200, -2200, 0, 7800), (10800, -2200, 11000, 7800),
        (5200, 200, 5400, 2800), (5200, 3600, 5400, 4400),
        (200, 4400, 2200, 4600), (3000, 4400, 5200, 4600),
        (200, 4600, 400, 7600), (3600, 4800, 3800, 7600),
    ):
        poche(ax, box)
    ax.plot([0.8, 4.8], [-2.1, -2.1], color="#1d4e89", lw=1.5)
    ax.plot([5.6, 10.0], [-2.1, -2.1], color="#1d4e89", lw=1.5)
    ax.add_patch(Arc((2.2, 4.4), 1.6, 1.6, theta1=0, theta2=90, ec="#8a5a2a", lw=0.7))
    ax.add_patch(Arc((5.4, 2.8), 1.6, 1.6, theta1=0, theta2=90, ec="#8a5a2a", lw=0.7))
    furn(ax, 1.2, 0.8, 2.0, 1.6, "#d9d3c7")
    furn(ax, 6.4, 0.8, 2.0, 1.6, "#d9d3c7")
    furn(ax, 0.6, 5.2, 1.2, 0.7, "#9bb7c4")
    for name, *box in ROOMS_FF:
        label(ax, name, box, 6.5)
    ax.text(5.4, -2.7, "balcony / cantilever 2.2 m", ha="center", fontsize=7)
    ax.annotate("", xy=(11, -3.3), xytext=(-0.2, -3.3), arrowprops=dict(arrowstyle="<->", color="#1c2430", lw=0.6))
    ax.text(5.4, -3.7, "11.2 m", ha="center", fontsize=7)
    north(ax, 14.2, 9.5)
    scalebar(ax, 12.2, -3.6, 5)
    ax.set_xlim(-1.4, 17.2)
    ax.set_ylim(-4.4, 13.2)
    _save(fig, "plan-ff.png")


def elev():
    fig, ax = _fig()
    ax.add_patch(Rectangle((0, 0), 16, 3.2, fc="#e7e1d6", ec="#1c1c1c", lw=0.8))
    ax.add_patch(Rectangle((-0.2, 3.2), 11.2, 3.4, fc="#efeae1", ec="#1c1c1c", lw=0.8))
    ax.add_patch(Rectangle((-1.1, 6.4), 13.0, 0.28, fc="#3a3e44"))
    ax.add_patch(Rectangle((16, 0), 7, 2.9, fc="#ddd6c8", ec="#1c1c1c", lw=0.8))
    ax.add_patch(Rectangle((4, 0.2), 5, 2.6, fc="#b7dbe6", ec="#16323c", lw=0.4))
    ax.add_patch(Rectangle((10, 0.4), 5, 2.4, fc="#b7dbe6", ec="#16323c", lw=0.4))
    ax.add_patch(Rectangle((0.6, 3.7), 4.2, 2.2, fc="#b7dbe6", ec="#16323c", lw=0.4))
    ax.add_patch(Rectangle((5.6, 3.7), 4.4, 2.2, fc="#b7dbe6", ec="#16323c", lw=0.4))
    for x in (4.8, 5.6, 6.4, 7.2, 8.2, 10.8, 11.6, 12.4, 13.2):
        ax.plot([x, x], [0.25, 2.75] if x < 9.5 else [0.45, 2.75], color="#16323c", lw=0.3)
    ax.add_patch(Rectangle((-6.2, 2.55), 6.0, 0.14, fc="#3a3e44"))
    ax.add_patch(Rectangle((-5.0, 0.35), 3.6, 0.7, fc="#2a2e33"))
    ax.add_patch(Circle((-5.0, 0.35), 0.32, fc="#1c1c1c"))
    ax.add_patch(Circle((-1.6, 0.35), 0.32, fc="#1c1c1c"))
    ax.add_patch(Circle((-8.6, 2.4), 1.35, fc="#2f6b3a", ec="#14301c", lw=0.3))
    ax.plot([-8.6, -8.6], [0, 1.2], color="#5a3a22", lw=2)
    ax.add_patch(Circle((12.3, 1.62), 0.16, fc="#1c1c1c"))
    ax.add_patch(Polygon([(12.15, 0.85), (12.45, 0.85), (12.52, 1.45), (12.08, 1.45)], closed=True, fc="#1c1c1c"))
    ax.plot([12.2, 12.05], [0, 0.9], color="#1c1c1c", lw=1.5)
    ax.plot([12.4, 12.55], [0, 0.9], color="#1c1c1c", lw=1.5)
    for z, text in ((0, "0.00"), (3.2, "3.20"), (6.6, "6.60")):
        ax.plot([23.2, 23.7], [z, z], color="#1c2430", lw=0.6)
        ax.text(23.9, z, text, fontsize=7, va="center")
    ax.annotate("", xy=(16, -0.55), xytext=(0, -0.55), arrowprops=dict(arrowstyle="<->", color="#1c2430", lw=0.6))
    ax.text(8, -0.95, "16.0 m", ha="center", fontsize=7)
    scalebar(ax, 17.5, -0.9, 5)
    ax.set_xlim(-10.6, 26.2)
    ax.set_ylim(-1.4, 7.5)
    _save(fig, "elev-south.png")


def section():
    fig, ax = _fig()
    ax.add_patch(Rectangle((0, 0), 12, 3.2, fc="#e4ddd0", ec="#1c1c1c", lw=0.8))
    ax.add_patch(Rectangle((-2.2, 3.0), 10, 3.6, fc="#efeae1", ec="#1c1c1c", lw=0.8))
    ax.add_patch(Rectangle((-3.0, 6.4), 11.6, 0.25, fc="#3a3e44"))
    ax.plot([-2.2, 7.8], [3.2, 3.2], color="#1c2430", lw=1.2)
    for z, text in ((0, "0.00"), (3.2, "3.20"), (6.6, "6.60")):
        ax.plot([9.2, 9.6], [z, z], color="#1c2430", lw=0.6)
        ax.text(9.8, z, text, fontsize=7, va="center")
    ax.text(4, -0.55, "Section looking west · upper floor steps back", ha="center", fontsize=8)
    scalebar(ax, 0, -1.15, 5)
    ax.set_xlim(-3.6, 12.4)
    ax.set_ylim(-1.6, 7.3)
    _save(fig, "section.png")


if __name__ == "__main__":
    plan_gf()
    plan_ff()
    elev()
    section()
    print("panels", OUT)
