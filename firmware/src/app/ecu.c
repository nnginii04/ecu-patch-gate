#include "ecu.h"

#include "hal.h"
#include "turn_signal.h"

/* 0x310 램프 명령: bit0 좌측, bit1 우측, bit2 비상등, bit3 시동.
 * 시동 비트는 아직 쓰지 않는다. */
#define CAN_ID_LAMP_CMD 0x310u
#define LAMP_CMD_LEFT   0x01u
#define LAMP_CMD_RIGHT  0x02u
#define LAMP_CMD_HAZARD 0x04u

static bool left_request;
static bool right_request;
static bool hazard_request;

void ecu_init(void)
{
    left_request = false;
    right_request = false;
    hazard_request = false;
    turn_signal_init();
    hal_pwm_set(HAL_PWM_LOW_BEAM, 0);
}

void ecu_step(uint32_t now_ms)
{
    hal_can_frame_t frame;

    while (hal_can_rx(&frame)) {
        if (frame.id == CAN_ID_LAMP_CMD && frame.dlc >= 1) {
            left_request = (frame.data[0] & LAMP_CMD_LEFT) != 0;
            right_request = (frame.data[0] & LAMP_CMD_RIGHT) != 0;
            hazard_request = (frame.data[0] & LAMP_CMD_HAZARD) != 0;
        }
    }

    turn_signal_step(left_request, right_request, hazard_request, now_ms);
}

int ecu_turn_state(void)
{
    return (int)turn_signal_state();
}
