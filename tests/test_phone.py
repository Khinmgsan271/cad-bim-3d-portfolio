import json
from pathlib import Path

import cadquery as cq
import trimesh

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "projects" / "09-smartphone" / "output"


def test_kite_s1_step_reimports():
    info = json.loads((OUT / "phone.json").read_text(encoding="utf-8"))
    imported = cq.importers.importStep(str(OUT / "KiteS1.step"))
    assert imported.solids().size() == info["step_solids"] == 9
    assert imported.val().Volume() > 50000


def test_kite_s1_glb_has_parts():
    scene = trimesh.load(OUT / "KiteS1.glb")
    assert "frame" in scene.graph.nodes_geometry
    assert "display" in scene.graph.nodes_geometry
