# CAD / BIM / 3D portfolio

Independent studies by **Khin Mg San**, a civil engineering student in Bangkok.

The published issue contains two working projects:

- **01 Lantern Court House** — an original two-storey courtyard house, drawn as a true-scale DXF and an 11-sheet A3 set (plans, elevations, sections, schedules, details), plotted to PDF and SVG.
- **04 PDF to DXF** — a Python tool that converts vector PDF geometry into a layered DXF, with a measured round-trip.

Federated BIM (07), the Kite S1 phone (09) and the automation library (15) are next. They are not in this issue. Projects 02, 03, 05, 06, 08 and 10–14 are not started.

Nothing in this repository is client work, employment, or a permit set. Sheet title blocks say so.

## Regenerate

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
PYTHONPATH=src .venv/bin/python scripts/generate_all.py
PYTHONPATH=src .venv/bin/python scripts/validate_outputs.py
.venv/bin/pytest
.venv/bin/python scripts/stage_site.py
```

DejaVu Sans is the sheet font (`fonts-dejavu-core` on Debian/Ubuntu).

## Site

Static files live in `site/`. GitHub Actions workflow `.github/workflows/pages.yml` copies the drawings into the site and deploys GitHub Pages. The site URL this repository is set up for is:

https://khinmgsan271.github.io/cad-bim-3d-portfolio/

Pages has to be enabled for the repository (Settings → Pages → GitHub Actions) before that URL serves the site.

## Layout

- `src/cadplatform/` — geometry, drawing generator, PDF converter
- `projects/01-luxury-villa/output/` — DXF, PDF, SVG, PNG
- `projects/04-pdf-to-dxf/demo/` — source PDF, converted DXF, accuracy report
- `PROGRESS.md` — what is done and what is not
- `CREDITS.md` — libraries

Open `projects/01-luxury-villa/output/LanternCourtHouse-model.dxf` to measure the house in millimetres.
