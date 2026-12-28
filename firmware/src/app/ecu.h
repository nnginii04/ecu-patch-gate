#ifndef ECU_H
#define ECU_H

#include <stdint.h>

void ecu_init(void);
/* 시간은 now_ms로만 들어온다. 펌웨어는 벽시계를 읽지 않는다. */
void ecu_step(uint32_t now_ms);

/* 트레이스용 조회 함수 */
int ecu_turn_state(void); /* turn_signal_state_t 값 */

#endif
