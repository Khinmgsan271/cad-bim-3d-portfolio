import ezdxf

from cadplatform.cli import audit_file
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


def test_pad_cut_and_fill_are_positive():
    facts = pad_takeoff()
    assert facts["cut_m3"] > 0
    assert facts["fill_m3"] > 0
    assert facts["cells"] == 96
