from pathlib import Path

import pytest

from sim.runner import (
    Frame,
    parse_candump,
    pulses,
    replay,
    run_scenario,
    trace_sha256,
)

PUBLIC = Path(__file__).resolve().parent.parent / "scenarios" / "public"
LEFT_ON = b"\x01"


def received_at(trace):
    return [row["t_ms"] for row in trace if row["rx"]]


@pytest.mark.parametrize("path", sorted(PUBLIC.glob("*.yaml")), ids=lambda path: path.stem)
def test_same_scenario_gives_same_trace_three_times(path, lib):
    hashes = set()
    for _ in range(3):
        hashes.add(trace_sha256(run_scenario(path, lib)[1]))
        # 점멸 도중(소등 구간)에 끝나는 재생을 끼워, 이전 상태가 남지 않는지도 본다.
        replay(lib, [Frame(0, 0x310, LEFT_ON)], step_ms=10, duration_ms=500)

    assert len(hashes) == 1


def test_hash_changes_when_trace_changes(lib):
    on_time = replay(lib, [Frame(0, 0x310, LEFT_ON)], step_ms=10, duration_ms=100)
    one_step_late = replay(lib, [Frame(10_000, 0x310, LEFT_ON)], step_ms=10, duration_ms=100)

    assert trace_sha256(on_time) != trace_sha256(one_step_late)


def test_blink_does_not_drift_when_step_does_not_divide_period(lib):
    # 330 ms는 20 ms로 나누어떨어지지 않는다. 오차가 쌓이면 0, 680, 1360, 2040이 된다.
    trace = replay(lib, [Frame(0, 0x310, LEFT_ON)], step_ms=20, duration_ms=2500)

    assert [start for start, _ in pulses(trace, "turn_left")] == [0, 660, 1320, 1980]


@pytest.mark.parametrize(("t_us", "expected_ms"), [(10_000, 10), (10_001, 20)])
def test_frame_arrives_at_first_step_after_its_timestamp(lib, t_us, expected_ms):
    trace = replay(lib, [Frame(t_us, 0x310, LEFT_ON)], step_ms=10, duration_ms=100)

    assert received_at(trace) == [expected_ms]


def test_frame_outside_duration_is_an_error(lib):
    with pytest.raises(ValueError, match="재생 시간 안에"):
        replay(lib, [Frame(100_000, 0x310, LEFT_ON)], step_ms=10, duration_ms=100)


def test_too_many_frames_in_one_step_is_an_error(lib):
    with pytest.raises(RuntimeError, match="수신 큐"):
        replay(lib, [Frame(0, 0x310, LEFT_ON)] * 65, step_ms=10, duration_ms=100)


def test_parse_reads_fields_and_sorts_by_time():
    frames = parse_candump("(0.200000) vcan0 320#0032\n\n(0.100000) vcan0 310#09\n")

    assert frames == [Frame(100_000, 0x310, b"\x09"), Frame(200_000, 0x320, b"\x00\x32")]


@pytest.mark.parametrize(
    "line",
    [
        "310#09",  # 시각 없음
        "(0.000000) vcan0 310#0",  # 데이터가 반 바이트
        "(0.000000) vcan0 310#001122334455667788",  # 9바이트
        "(0.000000) vcan0 310##009",  # CAN FD
    ],
)
def test_parse_rejects_unsupported_line_with_its_number(line):
    with pytest.raises(ValueError, match="2번째 줄"):
        parse_candump(f"(0.000000) vcan0 310#09\n{line}\n")
