from pathlib import Path

import pytest

from sim.runner import load_library, pulses, run_scenario

PUBLIC = Path(__file__).resolve().parent.parent / "scenarios" / "public"


@pytest.fixture(scope="session")
def lib():
    return load_library()


def test_left_turn_signal_blinks_three_times(lib):
    _, trace = run_scenario(PUBLIC / "SCN-TS-001.yaml", lib)

    assert len(trace) == 200
    assert [start for start, _ in pulses(trace, "turn_left")] == [0, 660, 1320]


# scenarios/public/에 YAML을 추가하면 자동으로 테스트가 된다.
@pytest.mark.parametrize("path", sorted(PUBLIC.glob("*.yaml")), ids=lambda path: path.stem)
def test_public_scenario(path, lib):
    scenario, trace = run_scenario(path, lib)

    for expected in scenario["expect"]:
        channel = expected["signal"].removeprefix("pwm.")
        found = pulses(trace, channel)

        edges = expected["rising_edges"]
        assert edges["min"] <= len(found) <= edges["max"], found

        on_time = expected["on_time_ms"]
        for _, duration in found:
            if duration is not None:
                assert on_time["min"] <= duration <= on_time["max"], found
