"""Legible plan and elevation drawings for the presentation board.

Drawn from the same coordinates as the DXF sheets, with filled rooms, thick
walls and the furniture blocks. These are board figures, not a replacement
for the plotted A3 set.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from cadplatform.study_house import (
    AX,
    AY,
    D,
    FFL_FF,
    FFL_GF,
    PARAPET_TOP,
    ROOF_TOS,
    W,
    furniture,
    openings,
    rooms,
    walls,
)

FINISH = {
    "engineered timber": "#e4d2b8",
    "600×600 porcelain tile": "#d5dde4",
    "stone paving, open to sky": "#c9d4bc",
    "paint on plaster, RC soffit": "#efe8dc",
}


def _plan(storey: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(12.5, 10.2), dpi=140)
    ax.set_aspect("equal")
    ax.set_xlim(-5200, W + 2800)
    ax.set_ylim(-5200, D + 2200)
    ax.axis("off")
    fig.patch.set_facecolor("white")
    for room in rooms():
        if room.storey != storey or room.name in {"Open to below", "Courtyard void"}:
            continue
        color = FINISH.get(room.finish, "#efe8dc")
        ax.add_patch(
            Rectangle((room.x0, room.y0), room.x1 - room.x0, room.y1 - room.y0, facecolor=color, edgecolor="none", zorder=1)
        )
        ax.text(
            (room.x0 + room.x1) / 2,
            room.y1 - (room.y1 - room.y0) * 0.28,
            f"{room.name}\n{room.area:.1f} m²",
            ha="center",
            va="center",
            fontsize=11,
            color="#1c2430",
            zorder=3,
        )
    for wall in walls():
        if wall.storey != storey or wall.kind == "railing":
            continue
        ax.add_patch(
            Rectangle(
                (wall.x0, wall.y0),
                wall.x1 - wall.x0,
                wall.y1 - wall.y0,
                facecolor="#2a2e33",
                edgecolor="#2a2e33",
                linewidth=0.4,
                zorder=2,
            )
        )
    for opening in openings():
        if opening.storey != storey:
            continue
        color = "#9fd0ea" if opening.kind == "window" else "#f4f1ea"
        ax.add_patch(
            Rectangle(
                (opening.x0, opening.y0),
                opening.x1 - opening.x0,
                opening.y1 - opening.y0,
                facecolor=color,
                edgecolor="#1c2430",
                linewidth=0.6,
                zorder=4,
            )
        )
    for item in furniture():
        if item["storey"] != storey:
            continue
        ax.add_patch(
            Rectangle(
                (item["x0"], item["y0"]),
                item["x1"] - item["x0"],
                item["y1"] - item["y0"],
                facecolor="#b08968",
                edgecolor="#5c4632",
                linewidth=0.8,
                zorder=5,
            )
        )
    for i in range(len(AX) - 1):
        ax.annotate(
            "",
            xy=(AX[i + 1], -1800),
            xytext=(AX[i], -1800),
            arrowprops={"arrowstyle": "<->", "color": "#1c2430", "lw": 0.8},
        )
        ax.text((AX[i] + AX[i + 1]) / 2, -2500, f"{(AX[i+1]-AX[i])/1000:.2f}", ha="center", fontsize=7)
    ax.annotate("", xy=(W, -3800), xytext=(0, -3800), arrowprops={"arrowstyle": "<->", "color": "#1c2430", "lw": 0.9})
    ax.text(W / 2, -4500, "15.50", ha="center", fontsize=8)
    for i in range(len(AY) - 1):
        ax.annotate(
            "",
            xy=(-1800, AY[i + 1]),
            xytext=(-1800, AY[i]),
            arrowprops={"arrowstyle": "<->", "color": "#1c2430", "lw": 0.8},
        )
        ax.text(-2600, (AY[i] + AY[i + 1]) / 2, f"{(AY[i+1]-AY[i])/1000:.2f}", ha="center", va="center", fontsize=7, rotation=90)
    title = "Ground floor" if storey == "GF" else "First floor"
    ax.set_title(f"{title}  ·  1:100  ·  from the model", loc="left", fontsize=13, color="#0e1c36", pad=8)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _level_mark(ax, x, z, label):
    ax.plot([x, x + 900], [z, z], color="#8d2e2a", lw=0.9, solid_capstyle="butt")
    ax.plot([x + 900, x + 1500], [z, z + 280], color="#8d2e2a", lw=0.9)
    ax.plot(x, z, marker=">", color="#8d2e2a", markersize=5)
    ax.text(x + 1600, z + 280, label, va="center", fontsize=8, color="#8d2e2a")


def _scale_bar(ax, x, y, length=5000):
    ax.add_patch(Rectangle((x, y), length, 180, facecolor="#0e1c36", edgecolor="#0e1c36", linewidth=0.4))
    ax.add_patch(Rectangle((x, y), length / 2, 180, facecolor="white", edgecolor="#0e1c36", linewidth=0.6))
    ax.text(x, y - 350, "0", fontsize=7, color="#0e1c36")
    ax.text(x + length / 2, y - 350, f"{length/2000:.1f}", fontsize=7, ha="center", color="#0e1c36")
    ax.text(x + length, y - 350, f"{length/1000:.0f} m", fontsize=7, ha="right", color="#0e1c36")
    ax.text(x, y + 320, "Scale 1:100", fontsize=8, color="#0e1c36")


def _elevation(face: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(12.5, 6.4), dpi=150)
    ax.set_xlim(-1200, W + 2800)
    ax.set_ylim(-1600, PARAPET_TOP + 900)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.add_patch(
        Rectangle((0, 0), W, PARAPET_TOP, facecolor="#efe8dc", edgecolor="#1b1916", linewidth=1.8, hatch="///", zorder=1)
    )
    ax.add_patch(Rectangle((0, ROOF_TOS), W, PARAPET_TOP - ROOF_TOS, facecolor="#d9d3c8", edgecolor="#1b1916", linewidth=1.0, hatch="...", zorder=2))
    for level, name in ((FFL_GF, "FFL 0.00"), (FFL_FF, "FFL 3.60"), (ROOF_TOS, "TOS 7.20"), (PARAPET_TOP, "Parapet 8.10")):
        _level_mark(ax, W + 80, level, name)
    wanted = "S" if face == "South" else "N"
    for opening in openings():
        if f"-{wanted}-" not in opening.wall_id:
            continue
        x0, x1 = sorted((opening.x0, opening.x1))
        if x1 - x0 < 50:
            x0, x1 = sorted((opening.y0, opening.y1))
        color = "#b7d7e6" if opening.kind == "window" else "#f7f4ee"
        ax.add_patch(
            Rectangle((x0, opening.sill_z), max(x1 - x0, 40), opening.height, facecolor=color, edgecolor="#1b1916", linewidth=1.1, zorder=3)
        )
    _scale_bar(ax, 400, -1100)
    ax.set_title(f"{face} elevation  ·  1:100  ·  from the model", loc="left", fontsize=13, color="#0e1c36")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _section(path: Path) -> None:
    """Long section looking north, with the court void and the storey levels."""
    fig, ax = plt.subplots(figsize=(12.5, 6.2), dpi=140)
    ax.set_xlim(-4200, W + 800)
    ax.set_ylim(-1800, PARAPET_TOP + 800)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.add_patch(
        Rectangle((0, 0), W, PARAPET_TOP, facecolor="#efe8dc", edgecolor="#1b1916", linewidth=1.8, hatch="///", zorder=1)
    )
    ax.add_patch(Rectangle((6925, 0), 10375 - 6925, ROOF_TOS, facecolor="white", edgecolor="#1b1916", linewidth=1.2, zorder=2))
    for level, name in ((0, "FFL 0.00"), (FFL_FF, "FFL 3.60"), (ROOF_TOS, "TOS 7.20")):
        _level_mark(ax, -2600, level, name)
    _scale_bar(ax, 400, -1100)
    ax.set_title("Section through the court  ·  1:100  ·  from the model", loc="left", fontsize=13, color="#0e1c36")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def write_board_drawings(folder: Path) -> dict[str, Path]:
    folder = Path(folder)
    made = {
        "gf": folder / "plan-gf.png",
        "ff": folder / "plan-ff.png",
        "south": folder / "elev-south.png",
        "north": folder / "elev-north.png",
        "section": folder / "section.png",
    }
    _plan("GF", made["gf"])
    _plan("FF", made["ff"])
    _elevation("South", made["south"])
    _elevation("North", made["north"])
    _section(made["section"])
    return made
