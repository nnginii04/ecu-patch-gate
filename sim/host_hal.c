/* HAL의 호스트 구현. sim_* 함수는 runner.py가 ctypes로 부른다. */
#include "hal.h"

#include <string.h>

#define QUEUE_LEN   64
#define ADC_CHANNELS 4

typedef struct {
    hal_can_frame_t frames[QUEUE_LEN];
    unsigned head;
    unsigned count;
} frame_queue_t;

static frame_queue_t rx_queue;
static frame_queue_t tx_queue;
static uint8_t pwm[HAL_PWM_COUNT];
static uint16_t adc[ADC_CHANNELS];

static bool queue_push(frame_queue_t *q, const hal_can_frame_t *frame)
{
    if (q->count == QUEUE_LEN) {
        return false;
    }
    q->frames[(q->head + q->count) % QUEUE_LEN] = *frame;
    q->count++;
    return true;
}

static bool queue_pop(frame_queue_t *q, hal_can_frame_t *out)
{
    if (q->count == 0) {
        return false;
    }
    *out = q->frames[q->head];
    q->head = (q->head + 1) % QUEUE_LEN;
    q->count--;
    return true;
}

/* --- 펌웨어가 부르는 쪽 --- */

bool hal_can_rx(hal_can_frame_t *out)
{
    return queue_pop(&rx_queue, out);
}

bool hal_can_tx(const hal_can_frame_t *frame)
{
    return queue_push(&tx_queue, frame);
}

void hal_pwm_set(hal_pwm_channel_t channel, uint8_t duty)
{
    if ((unsigned)channel < HAL_PWM_COUNT) {
        pwm[channel] = duty;
    }
}

uint16_t hal_adc_read(uint8_t channel)
{
    return channel < ADC_CHANNELS ? adc[channel] : 0;
}

/* --- 시뮬레이터가 부르는 쪽 --- */

void sim_reset(void)
{
    memset(&rx_queue, 0, sizeof rx_queue);
    memset(&tx_queue, 0, sizeof tx_queue);
    memset(pwm, 0, sizeof pwm);
    memset(adc, 0, sizeof adc);
}

bool sim_can_push_rx(uint32_t id, const uint8_t *data, uint8_t dlc)
{
    hal_can_frame_t frame = {.id = id, .dlc = dlc};

    if (dlc > sizeof frame.data) {
        return false;
    }
    memcpy(frame.data, data, dlc);
    return queue_push(&rx_queue, &frame);
}

uint8_t sim_pwm_get(int channel)
{
    return (channel >= 0 && channel < HAL_PWM_COUNT) ? pwm[channel] : 0;
}
