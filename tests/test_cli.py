import ezdxf

from cadplatform.advanced import generate_barrel, generate_crate
from cadplatform.cli import audit_file, layer_check, main, titleblock_check
from cadplatform.later import pad_takeoff


def test_audit_finds_an_unused_layer(tmp_path):
    doc = ezdxf.new()
    doc.layers.add("UNUSED")
    doc.modelspace().add_line((0, 0), (10, 0), dxfattribs={"layer": "A-WALL"})
    path = tmp_path / "sample.dxf"
    doc.saveas(path)
    report = audit_file(str(path))
    assert "UNUSED" in report["empty_layers"]
    assert report["entities"] == 1


def test_layer_and_titleblock_checks(tmp_path):
    doc = ezdxf.new()
    doc.layers.add("A-WALL")
    msp = doc.modelspace()
    msp.add_text("Khin Mg San", dxfattribs={"layer": "A-WALL", "height": 2.5}).set_placement((0, 0))
    msp.add_text("NOT FOR CONSTRUCTION", dxfattribs={"layer": "A-WALL", "height": 2.5}).set_placement((0, 5))
    path = tmp_path / "titled.dxf"
    doc.saveas(path)
    assert layer_check(str(path), ["A-WALL"])["ok"]
    assert not layer_check(str(path), ["A-WALL", "A-DIMS"])["ok"]
    assert titleblock_check(str(path))["ok"]
    assert main(["layers", str(path), "--require", "A-DIMS"]) == 1
    assert main(["titleblock", str(path)]) == 0
    csv_path = tmp_path / "q.csv"
    assert main(["quantities", "--csv", str(csv_path)]) == 0
    assert "gfa_enclosed_m2" in csv_path.read_text(encoding="utf-8")


def test_pad_cut_and_fill_are_positive():
    facts = pad_takeoff()
    assert facts["cut_m3"] > 0
    assert facts["fill_m3"] > 0
    assert facts["cells"] == 96


def test_crate_and_barrel_lods_drop_faces(tmp_path):
    crate = generate_crate(tmp_path / "crate")
    barrel = generate_barrel(tmp_path / "barrel")
    assert crate["lod_faces"]["Crate"] > crate["lod_faces"]["Crate-lod1"] * 5
    assert barrel["lod_faces"]["Barrel-lod0"] > barrel["lod_faces"]["Barrel-lod1"]
    assert barrel["hoops"] == 3
