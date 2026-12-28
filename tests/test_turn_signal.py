from pathlib import Path

import pytest

from sim.runner import Frame, load_library, pulses, replay, run_scenario

PUBLIC = Path(__file__).resolve().parent.parent / "scenarios" / "public"


@pytest.fixture(scope="session")
def lib():
    return load_library()


def test_left_turn_signal_blinks_three_times(lib):
    _, trace = run_scenario(PUBLIC / "SCN-TS-001.yaml", lib)

    assert len(trace) == 200
    assert [start for start, _ in pulses(trace, "turn_left")] == [0, 660, 1320]


def lamp_commands(lib, *commands, duration_ms=1000):
    """(시각 ms, 0x310 명령 바이트) 목록을 재생해 좌우 점등 구간을 돌려준다."""
    frames = [Frame(t_ms * 1000, 0x310, bytes([cmd])) for t_ms, cmd in commands]
    trace = replay(lib, frames, step_ms=10, duration_ms=duration_ms)
    return pulses(trace, "turn_left"), pulses(trace, "turn_right")


def test_right_request_blinks_only_right(lib):
    left, right = lamp_commands(lib, (0, 0x02))

    assert left == []
    assert right == [(0, 330), (660, 330)]


def test_hazard_blinks_both_sides_together(lib):
    left, right = lamp_commands(lib, (0, 0x04))

    assert left == right == [(0, 330), (660, 330)]


@pytest.mark.parametrize("cmd", [0x05, 0x06, 0x07])
def test_hazard_wins_over_turn_request(lib, cmd):
    left, right = lamp_commands(lib, (0, cmd))

    assert left == right == [(0, 330), (660, 330)]


def test_left_and_right_without_hazard_stays_off(lib):
    assert lamp_commands(lib, (0, 0x03)) == ([], [])


def test_changing_side_restarts_with_lamp_on(lib):
    # 500 ms는 좌측의 소등 구간이다. 우측은 남은 소등 시간을 기다리지 않고 바로 켜진다.
    left, right = lamp_commands(lib, (0, 0x01), (500, 0x02))

    assert left == [(0, 330)]
    assert right == [(500, 330)]


def test_releasing_hazard_returns_to_turn_request(lib):
    left, right = lamp_commands(lib, (0, 0x05), (500, 0x01))

    assert left == [(0, 330), (500, 330)]
    assert right == [(0, 330)]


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
