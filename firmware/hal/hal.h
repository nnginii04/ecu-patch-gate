/* 하드웨어 추상화 계층. 펌웨어는 이 4개 함수로만 바깥과 통신한다. */
#ifndef HAL_H
#define HAL_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint32_t id;
    uint8_t dlc; /* 유효한 data 바이트 수, 0~8 */
    uint8_t data[8];
} hal_can_frame_t;

typedef enum {
    HAL_PWM_TURN_LEFT = 0,
    HAL_PWM_TURN_RIGHT,
    HAL_PWM_LOW_BEAM,
    HAL_PWM_COUNT
} hal_pwm_channel_t;

/* 받은 프레임이 있으면 *out에 쓰고 true, 없으면 false. */
bool hal_can_rx(hal_can_frame_t *out);
/* 보내지 못하면 false. */
bool hal_can_tx(const hal_can_frame_t *frame);
/* duty: 0~100 (%) */
void hal_pwm_set(hal_pwm_channel_t channel, uint8_t duty);
uint16_t hal_adc_read(uint8_t channel);

#endif
