"""The validator refuses a bad call before Blender runs."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import pytest

from blender_ops.validate import OpError, clean


def test_box_size_must_be_positive():
    with pytest.raises(OpError, match="greater than zero"):
        clean("add_box", {"name": "A", "size": (1, 0, 1), "location": (0, 0, 0)})


def test_unknown_operation_is_refused():
    with pytest.raises(OpError, match="unknown operation"):
        clean("sculpt_magic", {})


def test_material_color_is_checked():
    with pytest.raises(OpError, match="between 0 and 1"):
        clean("assign_material", {"object": "A", "material": "Oak", "color": (2, 0, 0)})


def test_a_clean_cylinder_keeps_its_numbers():
    args = clean("add_cylinder", {"name": "Leg", "radius": 0.016, "depth": 0.4, "location": (0, 0, 0.2)})
    assert args["vertices"] == 24
    assert args["radius"] == 0.016
