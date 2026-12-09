"""Drafted plan and elevation panels. Same rooms as villa_v2."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Polygon, Rectangle

from cadplatform.villa_v2 import OPENINGS, ROOMS_FF, ROOMS_GF, _area

OUT = Path("/workspace/projects/01-luxury-villa/output/presentation/board")


def _fig():
    fig, ax = plt.subplots(figsize=(5.2, 6.6), dpi=150)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("#f7f4ee")
    return fig, ax


def _save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.06, facecolor="#f7f4ee")
    plt.close(fig)


def poche(ax, box):
    x0, y0, x1, y1 = [v / 1000 for v in box]
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#1c1c1c", ec="#1c1c1c", lw=0.3))


def label(ax, name, box):
    x0, y0, x1, y1 = [v / 1000 for v in box]
    ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.15, name, ha="center", va="center", fontsize=7, color="#1c2430", fontweight="bold")
    ax.text((x0 + x1) / 2, (y0 + y1) / 2 - 0.35, f"{_area(box):.1f} m²", ha="center", va="center", fontsize=6, color="#3a4250")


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
    ax.plot([4, 9], [0.1, 0.1], color="#1d4e89", lw=1.2)
    ax.plot([10, 15], [0.1, 0.1], color="#1d4e89", lw=1.2)
    # Door swings.
    for hinge, radius, theta1, theta2 in (
        ((1.8, 0.2), 1.0, 0, 90),
        ((9.0, 3.0), 0.9, 0, 90),
        ((3.5, 7.5), 0.9, 0, 90),
        ((11.0, 7.7), 0.9, 0, 90),
        ((16.0, 4.0), 0.9, 0, 90),
    ):
        ax.add_patch(Arc(hinge, radius * 2, radius * 2, theta1=theta1, theta2=theta2, ec="#8a5a2a", lw=0.7))
    for name, *box in ROOMS_GF:
        label(ax, name, box)
    ax.add_patch(Rectangle((-6.4, 2.2), 6.2, 6.0, fill=False, ec="#333", lw=0.8))
    ax.add_patch(Rectangle((-5.2, 4.2), 3.6, 1.8, fc="#2a2e33"))
    ax.add_patch(Circle((-3.5, -0.8), 1.1, fc="#2f6b3a", ec="#14301c", lw=0.4))
    ax.add_patch(Rectangle((2.0, -8.2), 7.0, 3.7, fc="#7eb8c9", ec="#1c4a58", lw=0.5))
    ax.set_xlim(-8.2, 24.2)
    ax.set_ylim(-9.2, 13.2)
    _save(fig, "plan-gf.png")


def plan_ff():
    fig, ax = _fig()
    ax.add_patch(Rectangle((0, 0), 16, 12, fill=False, ls="--", ec="#888", lw=0.7))
    for box in (
        (-200, -2200, 11000, -2000), (-200, 7600, 11000, 7800), (-200, -2200, 0, 7800),
        (10800, -2200, 11000, 7800), (7000, -2200, 7400, 2500), (7000, 3600, 7400, 7800),
    ):
        poche(ax, box)
    ax.plot([0.4, 6.8], [-2.1, -2.1], color="#1d4e89", lw=1.4)
    ax.add_patch(Arc((7.2, 2.0), 1.6, 1.6, theta1=0, theta2=90, ec="#8a5a2a", lw=0.7))
    for name, *box in ROOMS_FF:
        label(ax, name, box)
    ax.text(5.4, -2.7, "cantilever 2.2 m", ha="center", fontsize=7)
    ax.set_xlim(-1.6, 17.2)
    ax.set_ylim(-3.6, 13.0)
    _save(fig, "plan-ff.png")


def elev():
    fig, ax = _fig()
    ax.add_patch(Rectangle((0, 0), 16, 3.2, fc="#e7e1d6", ec="#1c1c1c", lw=0.8))
    ax.add_patch(Rectangle((-0.2, 3.2), 11.2, 3.4, fc="#efeae1", ec="#1c1c1c", lw=0.8))
    ax.add_patch(Rectangle((-1.1, 6.4), 13.0, 0.25, fc="#3a3e44"))
    ax.add_patch(Rectangle((16, 0), 7, 2.9, fc="#ddd6c8", ec="#1c1c1c", lw=0.8))
    ax.add_patch(Rectangle((4, 0.2), 5, 2.6, fc="#b7dbe6", ec="#16323c", lw=0.5))
    ax.add_patch(Rectangle((10, 0.4), 5, 2.4, fc="#b7dbe6", ec="#16323c", lw=0.5))
    ax.add_patch(Rectangle((0.4, 3.6), 6.4, 2.4, fc="#b7dbe6", ec="#16323c", lw=0.5))
    for x in (4.8, 5.6, 6.4, 7.2, 8.2):
        ax.plot([x, x], [0.2, 2.8], color="#16323c", lw=0.35)
    ax.add_patch(Rectangle((-6.2, 2.55), 6.0, 0.12, fc="#3a3e44"))
    ax.add_patch(Rectangle((-5.2, 0.4), 3.6, 1.0, fc="#2a2e33"))
    ax.add_patch(Circle((-8.2, 2.2), 1.3, fc="#2f6b3a", ec="#14301c", lw=0.4))
    ax.plot([-8.2, -8.2], [0, 1.1], color="#5a3a22", lw=2)
    ax.add_patch(Circle((12.4, 1.62), 0.16, fc="#1c1c1c"))
    ax.add_patch(Polygon([(12.25, 0.85), (12.55, 0.85), (12.62, 1.45), (12.18, 1.45)], closed=True, fc="#1c1c1c"))
    ax.plot([12.3, 12.15], [0, 0.9], color="#1c1c1c", lw=1.6)
    ax.plot([12.5, 12.65], [0, 0.9], color="#1c1c1c", lw=1.6)
    ax.text(24.2, 0, "0.00", fontsize=6, va="center")
    ax.text(24.2, 3.2, "3.20", fontsize=6, va="center")
    ax.text(24.2, 6.6, "6.60", fontsize=6, va="center")
    ax.set_xlim(-10.2, 26.5)
    ax.set_ylim(-0.4, 7.4)
    _save(fig, "elev-south.png")
    print("openings", len(OPENINGS))


if __name__ == "__main__":
    plan_gf()
    plan_ff()
    elev()
    print("panels", OUT)
