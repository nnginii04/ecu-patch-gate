# ecu-patch-gate

C로 쓴 가상 램프 ECU를 CAN 로그 리플레이로 돌리고, 코딩 에이전트가 낸 패치를 자동 검증으로 통과시키거나 되돌리는 프로젝트입니다. 지금은 첫 단계인 좌측 방향지시등만 동작합니다.

## 실행

C 컴파일러(macOS는 `xcode-select --install`), make, Python 3.11 이상이 필요합니다.

```sh
make test    # 펌웨어 빌드, .venv 준비, pytest 실행
make trace   # 첫 시나리오의 트레이스를 JSONL로 출력
```

`python3`가 3.11보다 낮으면 `make test PYTHON=python3.13`처럼 지정합니다.

## 구조

| 경로 | 내용 |
| --- | --- |
| `firmware/hal/hal.h` | 펌웨어가 바깥과 통신하는 함수 4개 |
| `firmware/src/app/` | 램프 제어 로직. `ecu_step(now_ms)`이 한 스텝 |
| `sim/host_hal.c` | HAL의 PC용 구현 |
| `sim/runner.py` | 가상 시계, 로그 재생, 트레이스 기록 |
| `scenarios/public/` | CAN 로그(candump 형식)와 기대값(YAML) |
| `gate/schema/` | 패치 제안 JSON 스키마. 아직 쓰는 코드는 없음 |

점멸 주기 같은 수치는 학습용 예시값이며 법규 적합성을 뜻하지 않습니다.
