"""DXF sheet setup, title block and plot export for the study drawings."""

from __future__ import annotations

from pathlib import Path

import ezdxf
from ezdxf.addons.drawing import Frontend, RenderContext, layout, svg
from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.enums import TextEntityAlignment
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cadplatform.study_house import drawing_index

SHEET_W = 420.0
SHEET_H = 297.0
FONT = "DejaVuSans.ttf"
FONT_B = "DejaVuSans-Bold.ttf"

LAYERS = [
    ("A-WALL", 7, "CONTINUOUS", 50),
    ("A-WALL-PATT", 7, "CONTINUOUS", 25),
    ("A-DOOR", 4, "CONTINUOUS", 25),
    ("A-GLAZ", 5, "CONTINUOUS", 18),
    ("A-FURN", 3, "CONTINUOUS", 13),
    ("A-DIMS", 1, "CONTINUOUS", 13),
    ("A-ANNO", 7, "CONTINUOUS", 18),
    ("A-GRID", 8, "CENTER", 9),
    ("A-TTLB", 7, "CONTINUOUS", 35),
    ("A-HATCH", 8, "CONTINUOUS", 13),
    ("A-HIDN", 8, "DASHED", 13),
    ("A-SECT", 1, "CONTINUOUS", 35),
    ("A-COLS", 7, "CONTINUOUS", 35),
    ("A-STRS", 4, "CONTINUOUS", 25),
    ("A-ROOF", 8, "CONTINUOUS", 18),
    ("A-SITE", 7, "CONTINUOUS", 25),
    ("A-SYMB", 7, "CONTINUOUS", 25),
    ("A-FLOR", 8, "CONTINUOUS", 13),
    ("A-DETL", 7, "CONTINUOUS", 35),
    ("A-RAIL", 7, "CONTINUOUS", 18),
]


def new_doc(dimlfac: float, ltscale: float) -> ezdxf.Drawing:
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LTSCALE"] = ltscale
    try:
        doc.styles.add("BODY", font=FONT)
        doc.styles.add("BODB", font=FONT_B)
    except ezdxf.DXFTableEntryError:
        pass
    for name, color, ltype, lw in LAYERS:
        if name in doc.layers:
            layer = doc.layers.get(name)
        else:
            layer = doc.layers.add(name)
        layer.dxf.color = color
        layer.dxf.lineweight = lw
        # ACI 7 and 8 plot as white or very light grey on a white sheet.
        # A true colour keeps the DXF honest in CAD and visible on the PDF.
        if color in (7, 8):
            layer.rgb = (20, 20, 20) if color == 7 else (90, 90, 90)
        if ltype != "CONTINUOUS":
            layer.dxf.linetype = ltype
    src = doc.dimstyles.get("EZDXF")
    src.dxf.dimtxt = 2.5
    src.dxf.dimasz = 1.8
    src.dxf.dimexe = 1.2
    src.dxf.dimexo = 1.0
    src.dxf.dimgap = 0.6
    src.dxf.dimtad = 1
    src.dxf.dimdec = 0
    src.dxf.dimlfac = dimlfac
    src.dxf.dimclrd = 1
    src.dxf.dimclre = 1
    src.dxf.dimclrt = 7
    src.dxf.dimtxsty = "BODY"
    src.dxf.dimlunit = 2
    return doc


def audit(doc: ezdxf.Drawing) -> list[str]:
    auditor = doc.audit()
    return [str(e) for e in auditor.errors]


def draw_titleblock(
    msp,
    number: str,
    title: str,
    scale: str,
    project: str = "LANTERN COURT HOUSE",
    study_id: str = "LC-27",
    subtitle: str = "Independent design study  ·  Bangkok climate",
) -> None:
    """ISO-like title strip along the bottom of an A3 sheet. Paper millimetres."""
    layer = {"layer": "A-TTLB"}
    msp.add_lwpolyline(
        [(8, 8), (412, 8), (412, 289), (8, 289)],
        close=True,
        dxfattribs={**layer, "lineweight": 50},
    )
    msp.add_lwpolyline(
        [(8, 8), (412, 8), (412, 46), (8, 46)],
        close=True,
        dxfattribs=layer,
    )
    # Vertical splits in the title strip.
    for x in (150, 250, 320, 370):
        msp.add_line((x, 8), (x, 46), dxfattribs=layer)
    msp.add_line((8, 27), (250, 27), dxfattribs=layer)
    msp.add_line((250, 27), (412, 27), dxfattribs=layer)

    def label(text, x, y, h=2.2, bold=False, align="ml"):
        attribs = {"layer": "A-TTLB", "style": "BODB" if bold else "BODY", "height": h}
        ent = msp.add_text(text, dxfattribs=attribs)
        halign = {"ml": TextEntityAlignment.MIDDLE_LEFT, "mc": TextEntityAlignment.MIDDLE_CENTER}.get(
            align, TextEntityAlignment.MIDDLE_LEFT
        )
        ent.set_placement((x, y), align=halign)

    label(project, 12, 36, 3.4, True)
    label(subtitle, 12, 30, 2.0)
    label(title, 12, 17, 3.0, True)
    label("NOT A COMMISSION  ·  NOT FOR CONSTRUCTION", 12, 12, 1.8)
    label("DRAWN", 254, 40, 1.6)
    label("Khin Mg San", 254, 34, 2.4, True)
    label("STUDY ID", 254, 22, 1.6)
    label(study_id, 254, 16, 2.4, True)
    label("SHEET", 324, 40, 1.6)
    label(number, 324, 33, 3.2, True)
    label("SCALE", 324, 22, 1.6)
    label(scale, 324, 16, 2.3, True)
    label("REV", 374, 40, 1.6)
    label("P01", 374, 33, 2.6, True)
    label("DATE", 374, 22, 1.6)
    label("2026-12-09", 374, 16, 2.0)
    numbers = [row["number"] for row in drawing_index()]
    if number in numbers and project == "LANTERN COURT HOUSE":
        label(f"{numbers.index(number) + 1} / {len(numbers)}", 391, 40, 1.7, align="mc")
    else:
        label("STUDY", 391, 40, 1.7, align="mc")


PLOT_CONFIG = Configuration(
    color_policy=ColorPolicy.COLOR_SWAP_BW,
    background_policy=BackgroundPolicy.WHITE,
)


def export_plots(doc: ezdxf.Drawing, stem: Path, png: bool = True) -> None:
    """Write SVG and PDF plots of a paper-space sheet. PNG is optional."""
    stem.parent.mkdir(parents=True, exist_ok=True)
    msp = doc.modelspace()
    backend = svg.SVGBackend()
    Frontend(RenderContext(doc), backend, config=PLOT_CONFIG).draw_layout(msp)
    page = layout.Page(SHEET_W, SHEET_H, layout.Units.mm, margins=layout.Margins.all(0))
    stem.with_suffix(".svg").write_text(backend.get_string(page), encoding="utf-8")

    fig = plt.figure(figsize=(SHEET_W / 25.4, SHEET_H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=PLOT_CONFIG).draw_layout(msp, finalize=True)
    fig.savefig(stem.with_suffix(".pdf"))
    if png:
        fig.savefig(stem.with_suffix(".png"), dpi=110)
    plt.close(fig)


class Pen:
    """Draw model-millimetre geometry into a sheet, scaled around an origin."""

    def __init__(self, msp, origin: tuple[float, float], scale: float, dimstyle: str = "EZDXF"):
        self.msp = msp
        self.ox, self.oy = origin
        self.scale = scale
        self.dimstyle = dimstyle

    def xy(self, x: float, y: float) -> tuple[float, float]:
        return (self.ox + x / self.scale, self.oy + y / self.scale)

    def line(self, x1, y1, x2, y2, layer, lw=25):
        self.msp.add_line(self.xy(x1, y1), self.xy(x2, y2), dxfattribs={"layer": layer, "lineweight": lw})

    def rect(self, x0, y0, x1, y1, layer, lw=25):
        pts = [self.xy(x0, y0), self.xy(x1, y0), self.xy(x1, y1), self.xy(x0, y1)]
        self.msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer, "lineweight": lw})

    def solid(self, x0, y0, x1, y1, layer="A-WALL-PATT"):
        if abs(x1 - x0) < 1 or abs(y1 - y0) < 1:
            return
        hatch = self.msp.add_hatch(dxfattribs={"layer": layer, "color": 7})
        hatch.set_solid_fill(rgb=(25, 25, 25))
        hatch.paths.add_polyline_path(
            [self.xy(x0, y0), self.xy(x1, y0), self.xy(x1, y1), self.xy(x0, y1)],
            is_closed=True,
        )

    def hatch_ansi(self, x0, y0, x1, y1, layer="A-HATCH", scale=0.15):
        if abs(x1 - x0) < 1 or abs(y1 - y0) < 1:
            return
        hatch = self.msp.add_hatch(dxfattribs={"layer": layer, "color": 8})
        hatch.set_pattern_fill("ANSI31", scale=scale)
        hatch.paths.add_polyline_path(
            [self.xy(x0, y0), self.xy(x1, y0), self.xy(x1, y1), self.xy(x0, y1)],
            is_closed=True,
        )

    def circle(self, x, y, r, layer, lw=18):
        self.msp.add_circle(self.xy(x, y), r / self.scale, dxfattribs={"layer": layer, "lineweight": lw})

    def arc(self, x, y, r, a0, a1, layer, lw=25):
        self.msp.add_arc(
            self.xy(x, y),
            r / self.scale,
            a0,
            a1,
            dxfattribs={"layer": layer, "lineweight": lw},
        )

    def text(self, content, x, y, h=250, layer="A-ANNO", align="mc", bold=False, rotation=0):
        attribs = {
            "layer": layer,
            "style": "BODB" if bold else "BODY",
            "height": h / self.scale,
            "rotation": rotation,
        }
        ent = self.msp.add_text(str(content), dxfattribs=attribs)
        mapping = {
            "mc": TextEntityAlignment.MIDDLE_CENTER,
            "ml": TextEntityAlignment.MIDDLE_LEFT,
            "mr": TextEntityAlignment.MIDDLE_RIGHT,
            "bl": TextEntityAlignment.BOTTOM_LEFT,
            "bc": TextEntityAlignment.BOTTOM_CENTER,
        }
        ent.set_placement(self.xy(x, y), align=mapping.get(align, TextEntityAlignment.MIDDLE_CENTER))

    def dim_h(self, x1, x2, y, dy):
        if abs(x2 - x1) < 20:
            return
        p1 = self.xy(x1, y)
        p2 = self.xy(x2, y)
        base = self.xy((x1 + x2) / 2.0, y + dy)
        dim = self.msp.add_linear_dim(
            base=base,
            p1=p1,
            p2=p2,
            dimstyle=self.dimstyle,
            dxfattribs={"layer": "A-DIMS"},
        )
        dim.render()

    def dim_v(self, y1, y2, x, dx):
        if abs(y2 - y1) < 20:
            return
        p1 = self.xy(x, y1)
        p2 = self.xy(x, y2)
        base = self.xy(x + dx, (y1 + y2) / 2.0)
        dim = self.msp.add_linear_dim(
            base=base,
            p1=p1,
            p2=p2,
            angle=90,
            dimstyle=self.dimstyle,
            dxfattribs={"layer": "A-DIMS"},
        )
        dim.render()
