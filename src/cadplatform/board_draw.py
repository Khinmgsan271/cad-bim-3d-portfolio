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
            fontsize=7,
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


def _elevation(face: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(12.5, 6.2), dpi=140)
    ax.set_xlim(-800, W + 800)
    ax.set_ylim(-800, PARAPET_TOP + 600)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.add_patch(Rectangle((0, 0), W, PARAPET_TOP, facecolor="#e6e0d6", edgecolor="#2a2e33", linewidth=1.2))
    ax.add_patch(Rectangle((0, ROOF_TOS), W, PARAPET_TOP - ROOF_TOS, facecolor="#d5cfc4", edgecolor="none"))
    for level, name in ((FFL_GF, "FFL 0.00"), (FFL_FF, "FFL 3.60"), (ROOF_TOS, "Roof 7.20")):
        ax.plot([0, W], [level, level], color="#8d2e2a", lw=0.6)
        ax.text(W + 120, level, name, va="center", fontsize=8, color="#8d2e2a")
    wanted = "S" if face == "South" else "N"
    for opening in openings():
        host = opening.wall_id
        if f"-{wanted}-" not in host:
            continue
        x0, x1 = sorted((opening.x0, opening.x1))
        if x1 - x0 < 50:
            x0, x1 = sorted((opening.y0, opening.y1))
        color = "#8ec4dc" if opening.kind == "window" else "#f7f4ee"
        ax.add_patch(Rectangle((x0, opening.sill_z), x1 - x0, opening.height, facecolor=color, edgecolor="#1c2430", linewidth=0.8))
    ax.set_title(f"{face} elevation  ·  1:100  ·  from the model", loc="left", fontsize=13, color="#0e1c36")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _section(path: Path) -> None:
    """Long section looking north, with the court void and the storey levels."""
    fig, ax = plt.subplots(figsize=(12.5, 6.2), dpi=140)
    ax.set_xlim(-800, W + 800)
    ax.set_ylim(-800, PARAPET_TOP + 600)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.add_patch(Rectangle((0, 0), W, PARAPET_TOP, facecolor="#e6e0d6", edgecolor="#2a2e33", linewidth=1.2))
    # Court opening in the slab, x from the shared COURT constant via the plan: 6925 to 10375.
    ax.add_patch(Rectangle((6925, 0), 10375 - 6925, ROOF_TOS, facecolor="white", edgecolor="#2a2e33", linewidth=0.8))
    for level, name in ((0, "0.00"), (FFL_FF, "3.60"), (ROOF_TOS, "7.20")):
        ax.plot([0, W], [level, level], color="#8d2e2a", lw=0.7)
        ax.text(W + 120, level, name, va="center", fontsize=8, color="#8d2e2a")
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
