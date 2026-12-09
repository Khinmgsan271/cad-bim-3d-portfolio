"""Checks for the published drawing set and the PDF converter."""

from pathlib import Path

from cadplatform.pdf2dxf import Segment, build_demo, cleanup
from cadplatform.study_house import validate_model
from scripts.validate_outputs import require_packages, validate_tree

ROOT = Path(__file__).resolve().parents[1]


def test_study_model_is_consistent():
    assert validate_model() == []


def test_collinear_segments_join():
    merged, stats = cleanup(
        [Segment(0, 0, 10, 0, "A-WALL"), Segment(10, 0, 25, 0, "A-WALL")],
        tol=0.2,
    )
    assert stats["collinear_joins"] == 1
    assert len(merged) == 1
    assert abs(merged[0].length - 25) < 0.01


def test_duplicate_segments_drop():
    merged, stats = cleanup(
        [Segment(0, 0, 5, 0, "A-WALL"), Segment(5, 0, 0, 0, "A-WALL")],
        tol=0.2,
    )
    assert stats["duplicates_removed"] == 1
    assert len(merged) == 1


def test_pdf_round_trip(tmp_path):
    report = build_demo(tmp_path)
    assert report["accuracy"]["max_error_mm"] <= 1.0
    assert report["accuracy"]["matched_within_mm"] == report["accuracy"]["reference_segments"]
    assert report["cleanup"]["duplicates_removed"] >= 1
    assert (tmp_path / "converted-plan.dxf").stat().st_size > 500


def test_published_files_validate():
    facts = validate_tree(ROOT)
    assert facts["problems"] == [], facts["problems"]
    assert require_packages(ROOT) == []
    assert len(facts["sheets"]) == 14
    assert facts.get("massing_vertices", 0) > 500
    assert facts["gfa"] > 250
