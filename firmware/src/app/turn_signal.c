#include "turn_signal.h"

#include "hal.h"

/* 학습용 예시값. 330 ms 점등 + 330 ms 소등이면 분당 약 91회다. */
#define TS_HALF_PERIOD_MS 330u

static turn_signal_state_t state;
static uint32_t phase_start_ms;

void turn_signal_init(void)
{
    state = TS_IDLE;
    phase_start_ms = 0;
    hal_pwm_set(HAL_PWM_TURN_LEFT, 0);
}

void turn_signal_step(bool left_request, uint32_t now_ms)
{
    if (!left_request) {
        state = TS_IDLE;
    } else if (state == TS_IDLE) {
        state = TS_ON;
        phase_start_ms = now_ms;
    } else if (now_ms - phase_start_ms >= TS_HALF_PERIOD_MS) {
        state = (state == TS_ON) ? TS_OFF : TS_ON;
        /* now_ms를 넣으면 스텝 간격만큼 오차가 쌓이므로 주기를 더한다. */
        phase_start_ms += TS_HALF_PERIOD_MS;
    }

    hal_pwm_set(HAL_PWM_TURN_LEFT, state == TS_ON ? 100 : 0);
}

turn_signal_state_t turn_signal_state(void)
{
    return state;
}
