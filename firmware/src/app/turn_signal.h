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
void turn_signal_step(bool left_request, uint32_t now_ms);
turn_signal_state_t turn_signal_state(void);

#endif
