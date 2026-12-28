"""가상 시계로 펌웨어를 돌리고 candump 로그를 재생해 트레이스를 만든다."""

import ctypes
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import NamedTuple

import yaml

LIB_PATH = Path(__file__).resolve().parent.parent / "build" / "libecu.so"

# firmware/hal/hal.h 의 hal_pwm_channel_t 순서
PWM_CHANNELS = {"turn_left": 0, "turn_right": 1, "low_beam": 2}
# firmware/src/app/turn_signal.h 의 turn_signal_state_t 순서
TURN_STATES = ("TS_IDLE", "TS_ON", "TS_OFF")

CANDUMP_LINE = re.compile(r"\((\d+)\.(\d{6})\)\s+\S+\s+([0-9A-Fa-f]+)#((?:[0-9A-Fa-f]{2}){0,8})")


class Frame(NamedTuple):
    t_us: int
    can_id: int
    data: bytes

    def __str__(self) -> str:
        return f"{self.can_id:03X}#{self.data.hex().upper()}"


def load_library(path: Path = LIB_PATH) -> ctypes.CDLL:
    lib = ctypes.CDLL(str(path))
    lib.sim_reset.argtypes = []
    lib.sim_reset.restype = None
    lib.sim_can_push_rx.argtypes = [ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint8]
    lib.sim_can_push_rx.restype = ctypes.c_bool
    lib.sim_pwm_get.argtypes = [ctypes.c_int]
    lib.sim_pwm_get.restype = ctypes.c_uint8
    lib.ecu_init.argtypes = []
    lib.ecu_init.restype = None
    lib.ecu_step.argtypes = [ctypes.c_uint32]
    lib.ecu_step.restype = None
    lib.ecu_turn_state.argtypes = []
    lib.ecu_turn_state.restype = ctypes.c_int
    return lib


def parse_candump(text: str) -> list[Frame]:
    frames = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        match = CANDUMP_LINE.fullmatch(line.strip())
        if match is None:
            raise ValueError(f"candump 형식이 아닙니다 ({number}번째 줄): {line!r}")
        sec, usec, can_id, data = match.groups()
        # 부동소수점 오차가 없도록 마이크로초 정수로 다룬다.
        frames.append(Frame(int(sec) * 1_000_000 + int(usec), int(can_id, 16), bytes.fromhex(data)))
    return sorted(frames, key=lambda frame: frame.t_us)


def replay(lib: ctypes.CDLL, frames: list[Frame], step_ms: int, duration_ms: int) -> list[dict]:
    """t=0부터 duration_ms 직전까지 step_ms 간격으로 ecu_step을 부른다."""
    lib.sim_reset()
    lib.ecu_init()

    trace = []
    next_frame = 0
    for now_ms in range(0, duration_ms, step_ms):
        received = []
        while next_frame < len(frames) and frames[next_frame].t_us <= now_ms * 1000:
            frame = frames[next_frame]
            if not lib.sim_can_push_rx(frame.can_id, frame.data, len(frame.data)):
                raise RuntimeError(f"수신 큐가 가득 찼습니다 (t={now_ms} ms)")
            received.append(str(frame))
            next_frame += 1

        lib.ecu_step(now_ms)

        trace.append(
            {
                "t_ms": now_ms,
                "rx": received,
                "pwm": {name: lib.sim_pwm_get(ch) for name, ch in PWM_CHANNELS.items()},
                "state": TURN_STATES[lib.ecu_turn_state()],
                "fault": 0,  # 고장 감지 기능이 생기면 펌웨어에서 읽는다.
            }
        )

    if next_frame < len(frames):
        # 조용히 버리면 명령이 빠진 채로 테스트가 통과할 수 있다.
        late = frames[next_frame]
        raise ValueError(f"재생 시간 안에 넣지 못한 프레임이 있습니다: t={late.t_us} us, {late}")
    return trace


def trace_lines(trace: list[dict]) -> list[str]:
    """트레이스를 JSONL로 바꾼다. 출력과 해시가 같은 글자를 쓴다."""
    return [json.dumps(row) for row in trace]


def trace_sha256(trace: list[dict]) -> str:
    """두 실행 결과가 같은지 비교할 때 쓰는 트레이스의 지문."""
    return hashlib.sha256("\n".join(trace_lines(trace)).encode()).hexdigest()


def run_scenario(path: Path, lib: ctypes.CDLL) -> tuple[dict, list[dict]]:
    """시나리오 파일을 읽어 실행하고 (시나리오, 트레이스)를 돌려준다."""
    scenario = yaml.safe_load(path.read_text(encoding="utf-8"))
    if scenario["faults"]:
        raise NotImplementedError("결함 주입은 아직 구현되지 않았습니다")
    frames = parse_candump((path.parent / scenario["log"]).read_text(encoding="utf-8"))
    return scenario, replay(lib, frames, scenario["step_ms"], scenario["duration_ms"])


def pulses(trace: list[dict], channel: str) -> list[tuple[int, int | None]]:
    """(켜진 시각, 켜져 있던 시간) 목록. 끝까지 켜져 있으면 시간은 None."""
    result = []
    start = None
    for row in trace:
        is_on = row["pwm"][channel] > 0
        if is_on and start is None:
            start = row["t_ms"]
        elif not is_on and start is not None:
            result.append((start, row["t_ms"] - start))
            start = None
    if start is not None:
        result.append((start, None))
    return result


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("사용법: python -m sim.runner <시나리오.yaml>")
    for line in trace_lines(run_scenario(Path(sys.argv[1]), load_library())[1]):
        print(line)
