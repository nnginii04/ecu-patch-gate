#ifndef TURN_SIGNAL_H
#define TURN_SIGNAL_H

#include <stdbool.h>
#include <stdint.h>

typedef enum {
    TS_IDLE = 0, /* 요청 없음 */
    TS_ON,       /* 점멸 중, 점등 구간 */
    TS_OFF       /* 점멸 중, 소등 구간 */
} turn_signal_state_t;

void turn_signal_init(void);
/* 비상등이 좌우 요청보다 우선한다. 비상등 없이 좌우가 함께 들어오면
 * 모순된 입력으로 보고 끈다. */
void turn_signal_step(bool left_request, bool right_request, bool hazard_request,
                      uint32_t now_ms);
turn_signal_state_t turn_signal_state(void);

#endif
