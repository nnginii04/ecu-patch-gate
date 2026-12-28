#include "turn_signal.h"

#include "hal.h"

/* 학습용 예시값. 330 ms 점등 + 330 ms 소등이면 분당 약 91회다. */
#define TS_HALF_PERIOD_MS 330u

typedef enum {
    SIDE_NONE = 0,
    SIDE_LEFT,
    SIDE_RIGHT,
    SIDE_BOTH
} side_t;

static turn_signal_state_t state;
static side_t active_side;
static uint32_t phase_start_ms;

static side_t select_side(bool left_request, bool right_request, bool hazard_request)
{
    if (hazard_request) {
        return SIDE_BOTH;
    }
    if (left_request == right_request) {
        return SIDE_NONE; /* 둘 다 없거나, 둘 다 있는 모순된 입력 */
    }
    return left_request ? SIDE_LEFT : SIDE_RIGHT;
}

void turn_signal_init(void)
{
    state = TS_IDLE;
    active_side = SIDE_NONE;
    phase_start_ms = 0;
    hal_pwm_set(HAL_PWM_TURN_LEFT, 0);
    hal_pwm_set(HAL_PWM_TURN_RIGHT, 0);
}

void turn_signal_step(bool left_request, bool right_request, bool hazard_request,
                      uint32_t now_ms)
{
    side_t side = select_side(left_request, right_request, hazard_request);

    if (side == SIDE_NONE) {
        state = TS_IDLE;
    } else if (state == TS_IDLE || side != active_side) {
        /* 새로 켜지거나 방향이 바뀌면 점등부터 다시 시작한다. */
        state = TS_ON;
        phase_start_ms = now_ms;
    } else if (now_ms - phase_start_ms >= TS_HALF_PERIOD_MS) {
        state = (state == TS_ON) ? TS_OFF : TS_ON;
        /* now_ms를 넣으면 스텝 간격만큼 오차가 쌓이므로 주기를 더한다. */
        phase_start_ms += TS_HALF_PERIOD_MS;
    }

    active_side = side;

    bool left_on = state == TS_ON && (side == SIDE_LEFT || side == SIDE_BOTH);
    bool right_on = state == TS_ON && (side == SIDE_RIGHT || side == SIDE_BOTH);
    hal_pwm_set(HAL_PWM_TURN_LEFT, left_on ? 100 : 0);
    hal_pwm_set(HAL_PWM_TURN_RIGHT, right_on ? 100 : 0);
}

turn_signal_state_t turn_signal_state(void)
{
    return state;
}
