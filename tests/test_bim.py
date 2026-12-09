from cadplatform.bim import seeded_clash_count


def test_seeded_pipe_through_beam_is_found():
    assert seeded_clash_count() >= 1
