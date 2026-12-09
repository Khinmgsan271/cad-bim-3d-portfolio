# 04 — Vector PDF to DXF

Independent tool by Khin Mg San.

`cadplatform.pdf2dxf` reads vector paths from a PDF (lines, rectangles, curves), maps stroke colour to CAD layers, snaps and deduplicates geometry, joins collinear segments, and writes a millimetre DXF.

```bash
PYTHONPATH=src python -m cadplatform.pdf2dxf input.pdf output.dxf
```

## Demo

`demo/source-plan.pdf` is a one-room plan drawn by ReportLab at 1:50, with a duplicate south wall on purpose. `demo/converted-plan.dxf` is the conversion. `demo/accuracy.json` records the round-trip: maximum error 0 mm on this file, and the duplicate removed.

The DXF is in paper millimetres (the PDF page), not in full model millimetres. Multiply by 50 to get the 10 m × 7 m room.

## Limits

Raster scans, photos, solid hatches and SHX text are not reconstructed. The tool does not guess a scale from a title block; the demo states its scale.
