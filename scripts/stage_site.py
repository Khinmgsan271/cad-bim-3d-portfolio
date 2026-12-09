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
        {".dxf", ".dwg", ".pdf", ".svg", ".png", ".json", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip", ".mp4", ".webm", ".webp"},
    )
    copy_tree(
        ROOT / "projects" / "02-commercial-tower" / "output",
        SITE / "02",
        {".dxf", ".dwg", ".pdf", ".png", ".json", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip", ".mp4", ".webm", ".webp"},
    )
    copy_tree(
        ROOT / "projects" / "03-seismic-house" / "output",
        SITE / "03",
        {".dxf", ".dwg", ".pdf", ".png", ".json", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip", ".mp4", ".webm", ".webp"},
    )
    copy_tree(
        ROOT / "projects" / "04-pdf-to-dxf" / "demo",
        SITE / "04",
        {".dxf", ".dwg", ".pdf", ".png", ".json", ".zip", ".webp"},
    )
    copy_tree(
        ROOT / "projects" / "05-highway" / "output",
        SITE / "05",
        {".dxf", ".dwg", ".pdf", ".png", ".json", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip", ".mp4", ".webm", ".webp"},
    )
    copy_tree(
        ROOT / "projects" / "06-drainage" / "output",
        SITE / "06",
        {".dxf", ".dwg", ".pdf", ".png", ".json", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip", ".mp4", ".webm", ".webp"},
    )
    copy_tree(
        ROOT / "projects" / "07-federated-bim" / "output",
        SITE / "07",
        {".ifc", ".glb", ".gltf", ".bin", ".obj", ".blend", ".zip", ".csv", ".json", ".png", ".pdf", ".mp4", ".dxf", ".dwg", ".svg", ".webp"},
    )
    for number, folder, suffixes in (
        ("08", "08-pad-takeoff", {".dxf", ".dwg", ".pdf", ".png", ".json", ".glb", ".zip", ".webp"}),
        ("10", "10-reading-room", {".dxf", ".dwg", ".pdf", ".png", ".json", ".glb", ".zip", ".mp4", ".webm", ".webp"}),
        ("11", "11-desk-lamp", {".step", ".stl", ".glb", ".png", ".pdf", ".json", ".dxf", ".dwg", ".zip", ".webp"}),
        ("12", "12-stool", {".step", ".stl", ".glb", ".png", ".pdf", ".json", ".dxf", ".dwg", ".zip", ".webp"}),
        ("13", "13-crate", {".glb", ".png", ".pdf", ".json", ".dxf", ".dwg", ".zip", ".webp"}),
        ("14", "14-barrel", {".glb", ".png", ".pdf", ".json", ".dxf", ".dwg", ".zip", ".webp"}),
        ("15", "15-cad-cli", {".png", ".pdf", ".json", ".zip", ".webp"}),
        ("16", "16-blender-ops", {".png", ".json", ".glb", ".fbx", ".stl", ".blend"}),
    ):
        copy_tree(ROOT / "projects" / folder / "output", SITE / number, suffixes)
    copy_tree(
        ROOT / "projects" / "09-smartphone" / "output",
        SITE / "09",
        {".step", ".stl", ".glb", ".svg", ".png", ".mp4", ".json", ".dxf", ".dwg", ".pdf", ".webp"},
    )
    print("staged", SITE)


if __name__ == "__main__":
    main()
