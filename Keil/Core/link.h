#ifndef LINK_H
#define LINK_H
#include <stdint.h>
extern volatile uint8_t selected_task;
extern volatile uint32_t task_events, result_events, request_id;
extern volatile char recognized_letter;
void link_hmi_byte(uint8_t value);
void link_camera_byte(uint8_t value);
void link_reset_hmi(void);
void link_reset_camera(void);
void link_poll(uint32_t now);
void link_send_camera(const char *text);
void link_show_result(char letter);
#endif

