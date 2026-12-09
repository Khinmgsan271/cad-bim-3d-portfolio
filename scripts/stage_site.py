#!/usr/bin/env python3
"""Copy published drawing files into the site folder for GitHub Pages."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site" / "files"


def copy_tree(src: Path, dest: Path, suffixes: set[str]) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for path in src.rglob("*"):
        if path.is_file() and path.suffix.lower() in suffixes:
            target = dest / path.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)


def main() -> None:
    if SITE.exists():
        shutil.rmtree(SITE)
    copy_tree(
        ROOT / "projects" / "01-luxury-villa" / "output",
        SITE / "01",
        {".dxf", ".dwg", ".pdf", ".svg", ".png", ".json", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip"},
    )
    copy_tree(
        ROOT / "projects" / "02-commercial-tower" / "output",
        SITE / "02",
        {".dxf", ".dwg", ".pdf", ".png", ".json", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip"},
    )
    copy_tree(
        ROOT / "projects" / "03-seismic-house" / "output",
        SITE / "03",
        {".dxf", ".dwg", ".pdf", ".png", ".json", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip"},
    )
    copy_tree(
        ROOT / "projects" / "04-pdf-to-dxf" / "demo",
        SITE / "04",
        {".dxf", ".dwg", ".pdf", ".png", ".json", ".zip"},
    )
    copy_tree(
        ROOT / "projects" / "05-highway" / "output",
        SITE / "05",
        {".dxf", ".dwg", ".pdf", ".png", ".json", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip"},
    )
    copy_tree(
        ROOT / "projects" / "06-drainage" / "output",
        SITE / "06",
        {".dxf", ".dwg", ".pdf", ".png", ".json", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip"},
    )
    copy_tree(
        ROOT / "projects" / "07-federated-bim" / "output",
        SITE / "07",
        {".ifc", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip", ".csv", ".json", ".png", ".pdf", ".mp4"},
    )
    copy_tree(
        ROOT / "projects" / "09-smartphone" / "output",
        SITE / "09",
        {".step", ".stl", ".glb", ".svg", ".png", ".mp4", ".json"},
    )
    print("staged", SITE)


if __name__ == "__main__":
    main()
