#!/usr/bin/env python3
"""Cycles frames for every published board, then OpenImageDenoise on the PNGs."""

from __future__ import annotations

import json
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OIDN = Path("/tmp/oidn-2.3.3.x86_64.linux/bin/oidnDenoise")
ASSETS = ROOT / "assets" / "cc0"
TEX = {
    "plaster": str(ASSETS / "plastered_wall_diff_1k.jpg"),
    "timber": str(ASSETS / "wood_floor_deck_diff_1k.jpg"),
    "concrete": str(ASSETS / "concrete_floor_worn_001_diff_1k.jpg"),
    "metal": str(ASSETS / "metal_plate_diff_1k.jpg"),
}
HDRI = str(ASSETS / "venice_sunset_1k.hdr")


def view(folder: Path, name, eye, target, lens, size):
    return {"name": name, "path": str(folder / f"{name}.png"), "eye": eye, "target": target, "lens": lens, "size": size}


def render(spec: dict) -> list[Path]:
    path = Path("/tmp/cycles-spec.json")
    path.write_text(json.dumps(spec), encoding="utf-8")
    subprocess.run(
        ["blender", "--background", "--python", str(ROOT / "scripts" / "render_cycles.py"), "--", str(path)],
        check=True,
    )
    return [Path(v["path"]) for v in spec["views"]]


def denoise(png: Path) -> None:
    image = Image.open(png).convert("RGB")
    width, height = image.size
    pixels = np.flipud(np.asarray(image).astype(np.float32) / 255.0)
    src = Path("/tmp/oidn-in.pfm")
    dst = Path("/tmp/oidn-out.pfm")
    with src.open("wb") as handle:
        handle.write(f"PF\n{width} {height}\n-1.0\n".encode())
        handle.write(pixels.tobytes())
    subprocess.run([str(OIDN), "--ldr", str(src), "-o", str(dst), "--quality", "balanced"], check=True)
    raw = dst.read_bytes()
    header, _, body = raw.partition(b"\n")
    dims, _, rest = body.partition(b"\n")
    _scale, _, data = rest.partition(b"\n")
    w, h = (int(n) for n in dims.split())
    count = w * h * 3
    values = np.array(struct.unpack("<" + "f" * count, data[: count * 4]), dtype=np.float32)
    out = np.flipud(values.reshape(h, w, 3))
    Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8)).save(png)
    print("denoised", png.name)


def main() -> None:
    made: list[Path] = []
    villa = ROOT / "projects" / "01-luxury-villa" / "output" / "presentation" / "views"
    made += render(
        {
            "glb": str(ROOT / "projects" / "01-luxury-villa" / "output" / "LanternCourtHouse-presentation.glb"),
            "samples": 64,
            "hdri": HDRI,
            "textures": TEX,
            "landscape": [[-6, -4], [18, -3], [-4, 16], [20, 14], [8, -7], [22, 4]],
            "views": [
                view(villa, "hero", [-16, -12, 7], [8, 6, 3], 28, [1400, 900]),
                view(villa, "living", [2.5, 1.8, 1.6], [2.5, 6.8, 1.5], 24, [900, 640]),
                view(villa, "stair", [6.2, 9.6, 1.6], [9.5, 11.0, 2.6], 24, [900, 640]),
                view(villa, "gallery", [5.6, 6.4, 5.4], [9.2, 6.4, 2.4], 24, [900, 640]),
            ],
        }
    )
    bim = ROOT / "projects" / "07-federated-bim" / "output" / "presentation" / "views"
    made += render(
        {
            "glb": str(ROOT / "projects" / "07-federated-bim" / "output" / "LanternCourtHouse-federated.glb"),
            "samples": 48,
            "hdri": HDRI,
            "textures": TEX,
            "views": [
                view(bim, "hero", [-16, -12, 7], [8, 6, 3], 28, [1400, 900]),
                view(bim, "living", [2.5, 1.8, 1.6], [2.5, 6.8, 1.5], 24, [900, 640]),
                view(bim, "stair", [6.2, 9.6, 1.6], [9.5, 11.0, 2.6], 24, [900, 640]),
                view(bim, "isometric", [28, -14, 22], [8, 6, 4], 32, [1000, 760]),
                {
                    **view(bim, "exploded", [32, -16, 28], [8, 6, 10], 32, [1000, 760]),
                    "offsets": [
                        {"name": "structure", "offset": [0, 0, 6.5]},
                        {"name": "mep", "offset": [0, 0, 13.0]},
                    ],
                },
            ],
        }
    )
    others = [
        (
            ROOT / "projects" / "02-commercial-tower" / "output" / "CourtlineTower.glb",
            ROOT / "projects" / "02-commercial-tower" / "output" / "presentation",
            [[-8, -6], [48, -4], [46, 36], [-6, 34]],
            [view(ROOT / "projects" / "02-commercial-tower" / "output" / "presentation", "hero", [-18, -16, 28], [20, 16, 16], 28, [1200, 800]),
             view(ROOT / "projects" / "02-commercial-tower" / "output" / "presentation", "isometric", [55, -24, 48], [20, 16, 18], 32, [1200, 800])],
        ),
        (
            ROOT / "projects" / "03-seismic-house" / "output" / "RingTieHouse.glb",
            ROOT / "projects" / "03-seismic-house" / "output" / "presentation",
            [[-3, -3], [12, -2], [13, 10], [-2, 10]],
            [view(ROOT / "projects" / "03-seismic-house" / "output" / "presentation", "hero", [-8, -8, 5], [5, 4, 1.5], 32, [1200, 800]),
             view(ROOT / "projects" / "03-seismic-house" / "output" / "presentation", "isometric", [16, -8, 8], [5, 4, 1.5], 32, [1200, 800])],
        ),
        (
            ROOT / "projects" / "05-highway" / "output" / "ShortCorridor.glb",
            ROOT / "projects" / "05-highway" / "output" / "presentation",
            [],
            [view(ROOT / "projects" / "05-highway" / "output" / "presentation", "hero", [40, -25, 55], [160, 30, 43], 28, [1200, 800]),
             view(ROOT / "projects" / "05-highway" / "output" / "presentation", "isometric", [80, -40, 70], [200, 40, 43], 32, [1200, 800])],
        ),
        (
            ROOT / "projects" / "06-drainage" / "output" / "ThreeCatchmentDrain.glb",
            ROOT / "projects" / "06-drainage" / "output" / "presentation",
            [],
            [view(ROOT / "projects" / "06-drainage" / "output" / "presentation", "hero", [15, -12, 22], [45, 0, 18], 32, [1200, 800]),
             view(ROOT / "projects" / "06-drainage" / "output" / "presentation", "isometric", [30, -18, 28], [70, 0, 18], 32, [1200, 800])],
        ),
    ]
    for glb, _folder, trees, views in others:
        spec = {"glb": str(glb), "samples": 48, "hdri": HDRI, "textures": TEX, "views": views}
        if trees:
            spec["landscape"] = trees
        made += render(spec)
    if OIDN.exists():
        for png in made:
            denoise(png)
    else:
        print("oidn missing, frames left noisy")


if __name__ == "__main__":
    sys.exit(main() or 0)
