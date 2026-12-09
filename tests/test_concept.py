"""The concept studies have to reproduce their own arithmetic."""

from cadplatform.concept import (
    PIPE_SLOPE,
    drainage_network,
    highway_earthwork,
    highway_profile,
    seismic_check,
    tower_facts,
)


def test_tower_area_is_plate_times_floors():
    facts = tower_facts()
    assert facts["gfa_m2"] == facts["footprint_m2"] * facts["floors"]
    assert facts["floors"] == 12
    assert facts["height_m"] == 46.8


def test_seismic_shear_follows_the_stated_coefficient():
    facts = seismic_check()
    assert abs(facts["base_shear_kN"] - facts["Cs"] * facts["seismic_weight_kN"]) < 0.05
    assert facts["drift_ratio"] == round((facts["drift_mm"] / 1000) / facts["height_m"], 5)


def test_highway_profile_and_curve():
    assert highway_profile(0) == 42.0
    assert abs(highway_profile(280) - (42.0 + 0.012 * 280)) < 1e-9
    facts = highway_earthwork()
    assert facts["cut_m3"] > 0 and facts["fill_m3"] > 0
    assert abs(facts["curve_length_m"] - 300.0 * (3.141592653589793 * 30 / 180)) < 0.02


def test_drainage_picks_a_pipe_that_can_carry_the_flow():
    facts = drainage_network()
    total = 0.0
    for pipe in facts["pipes"]:
        total = round(total + pipe["Q_local_m3s"], 4)
        assert pipe["Q_total_m3s"] == total or abs(pipe["Q_total_m3s"] - total) < 0.0002
        assert pipe["capacity_m3s"] >= pipe["Q_total_m3s"]
        assert pipe["slope"] == PIPE_SLOPE
