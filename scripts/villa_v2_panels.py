"""Tight plan and elevation panels for the villa board. Same sizes as villa_v2."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

OUT = Path("/workspace/projects/01-luxury-villa/output/presentation/board")


def _fig():
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=160)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")
    return fig, ax


def _save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.04, facecolor="white")
    plt.close(fig)


def plan_gf():
    fig, ax = _fig()
    ax.add_patch(Rectangle((0, 0), 16.5, 12, fill=False, lw=2.2, ec="#1c1c1c"))
    ax.add_patch(Rectangle((0.2, 0.2), 16.1, 11.6, fill=False, lw=0.6, ec="#1c1c1c"))
    for box, color in (
        ((2.5, 2.8, 2.7, 1.2), "#6e8f72"),
        ((1.8, 4.5, 1.0, 1.1), "#8a6a4a"),
        ((3.0, 4.8, 1.6, 1.2), "#c4a15a"),
        ((10.5, 2.5, 4.0, 1.7), "#6e5a48"),
    ):
        ax.add_patch(Rectangle((box[0], box[1]), box[2], box[3], fc=color, ec="#1c1c1c", lw=0.6))
    ax.add_patch(Rectangle((-6.2, 2.5), 5.8, 6.0, fill=False, lw=1.2, ec="#333"))
    ax.add_patch(Rectangle((-5.4, 4.2), 4.2, 1.8, fc="#2a2e33", ec="#111", lw=0.5))
    ax.add_patch(Circle((-4.2, -1.5), 1.3, fc="#2f6b3a", ec="#14301c", lw=0.6))
    ax.add_patch(Circle((4.0, -4.2), 1.5, fc="#2f6b3a", ec="#14301c", lw=0.6))
    ax.add_patch(Rectangle((2.5, -6.5), 7.0, 3.2, fc="#7eb8c9", ec="#1c4a58", lw=0.6))
    ax.annotate("16.5 m", (8.2, 12.35), ha="center", fontsize=8)
    ax.annotate("12.0 m", (-0.4, 6), ha="right", va="center", fontsize=8, rotation=90)
    ax.set_xlim(-8.2, 18.2)
    ax.set_ylim(-8.0, 13.4)
    _save(fig, "plan-gf.png")


def plan_ff():
    fig, ax = _fig()
    ax.add_patch(Rectangle((0, -1.8), 16.5, 13.8, fc="#f4efe6", ec="#1c1c1c", lw=2.2))
    ax.add_patch(Rectangle((0, 0), 16.5, 12, fill=False, ls="--", lw=0.7, ec="#888"))
    ax.add_patch(Rectangle((3.0, 2.6), 3.2, 2.2, fc="#8d6b4a", ec="#1c1c1c", lw=0.6))
    ax.add_patch(Rectangle((13.6, 6.4), 1.6, 4.2, fc="#d7c4a3", ec="#1c1c1c", lw=0.6))
    ax.plot([1.5, 9.0], [-1.6, -1.6], color="#1d4e89", lw=2)
    ax.annotate("cantilever 1.8 m", (8.2, -2.3), ha="center", fontsize=8)
    ax.set_xlim(-1.2, 17.6)
    ax.set_ylim(-3.2, 12.6)
    _save(fig, "plan-ff.png")


def elev():
    fig, ax = _fig()
    ax.add_patch(Rectangle((0, 0), 16.5, 3.2, fc="#e7e1d6", ec="#1c1c1c", lw=1.4))
    ax.add_patch(Rectangle((0, 3.2), 16.5, 3.2, fc="#efeae1", ec="#1c1c1c", lw=1.4))
    ax.add_patch(Rectangle((-0.9, 6.4), 18.3, 0.25, fc="#4a4e53", ec="#222", lw=0.6))
    ax.add_patch(Rectangle((1.5, 0.2), 7.5, 2.6, fc="#9fd0de", ec="#16323c", lw=0.8))
    ax.add_patch(Rectangle((1.5, 3.6), 7.5, 2.4, fc="#9fd0de", ec="#16323c", lw=0.8))
    for x in (2.4, 3.3, 4.2, 5.1, 6.0, 6.9, 7.8):
        ax.plot([x, x], [0.2, 2.8], color="#16323c", lw=0.4)
        ax.plot([x, x], [3.6, 6.0], color="#16323c", lw=0.4)
    ax.add_patch(Rectangle((-6.2, 2.55), 5.8, 0.12, fc="#4a4e53"))
    ax.add_patch(Rectangle((-5.4, 0.4), 4.2, 1.1, fc="#2a2e33"))
    # Tree.
    ax.add_patch(Circle((-8.0, 2.8), 1.6, fc="#2f6b3a", ec="#14301c"))
    ax.plot([-8.0, -8.0], [0, 1.4], color="#5a3a22", lw=3)
    # Person, about 1.75 m, standing against the wall.
    ax.add_patch(Circle((12.15, 1.62), 0.16, fc="#1c1c1c"))
    ax.add_patch(Polygon([(12.0, 0.9), (12.3, 0.9), (12.42, 1.48), (11.88, 1.48)], closed=True, fc="#1c1c1c"))
    ax.plot([12.05, 11.9], [0, 0.95], color="#1c1c1c", lw=2.4)
    ax.plot([12.25, 12.4], [0, 0.95], color="#1c1c1c", lw=2.4)
    ax.annotate("0.00", (16.7, 0), fontsize=7, va="center")
    ax.annotate("3.20", (16.7, 3.2), fontsize=7, va="center")
    ax.annotate("6.65", (16.7, 6.65), fontsize=7, va="center")
    ax.set_xlim(-10.2, 19.2)
    ax.set_ylim(-0.4, 7.6)
    _save(fig, "elev-south.png")


if __name__ == "__main__":
    plan_gf()
    plan_ff()
    elev()
    print("panels", OUT)
