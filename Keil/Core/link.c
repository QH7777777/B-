#include "link.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

volatile uint8_t selected_task;
volatile uint32_t task_events, result_events, request_id;
volatile char recognized_letter;
static uint8_t frame[5], frame_length;
static char line[96];
static unsigned line_length;
static uint8_t dropping_line, awaiting_result;
static uint32_t requested_at, current_time;

void link_reset_hmi(void) { frame_length = 0; }
void link_reset_camera(void) { line_length = 0; dropping_line = 1; }

static void select_task(uint8_t task)
{
    char command[48];
    selected_task = task;
    task_events++;
    awaiting_result = 0;
    recognized_letter = 0;
    link_show_result(0);
    /* Cancel a previous read even when switching to a non-vision task. */
    link_send_camera("STOP\n");
    if (task == 2) {
        request_id++;
        if (request_id == 0) request_id = 1;
        sprintf(command, "MODE,TOP\nREAD,%lu\n", (unsigned long)request_id);
        link_send_camera(command);
        requested_at = current_time;
        awaiting_result = 1;
    }
}

void link_hmi_byte(uint8_t value)
{
    if (value == 0xA5) {
        frame[0] = value;
        frame_length = 1;
        return;
    }
    if (frame_length == 0) return;
    if ((frame_length == 1 && value > 5) || (frame_length >= 2 && value != 0xFF)) {
        frame_length = 0;
        return;
    }
    frame[frame_length++] = value;
    if (frame_length == 5) {
        frame_length = 0;
        select_task(frame[1]);
    }
}

static void camera_line(void)
{
    char *end, *payload;
    unsigned long id;
    int is_result = strncmp(line, "RESULT,", 7) == 0;
    int is_failure = strncmp(line, "FAIL,", 5) == 0;
    if (!awaiting_result || selected_task != 2 || (!is_result && !is_failure)) return;
    payload = line + (is_result ? 7 : 5);
    if (*payload < '0' || *payload > '9') return;
    id = strtoul(payload, &end, 10);
    if (*end != ',' || id != request_id) return;
    payload = end + 1;
    if (is_result) {
        if (payload[0] < 'A' || payload[0] > 'E' || payload[1] != ',') return;
        recognized_letter = payload[0];
        result_events++;
    } else {
        recognized_letter = 0;
    }
    awaiting_result = 0;
    link_show_result(recognized_letter);
}

void link_camera_byte(uint8_t value)
{
    if (value == '\n') {
        if (!dropping_line && line_length) {
            line[line_length] = 0;
            camera_line();
        }
        dropping_line = 0;
        line_length = 0;
    } else if (value != '\r' && !dropping_line) {
        if (value < 32 || value > 126 || line_length >= sizeof(line) - 1) {
            dropping_line = 1;
            line_length = 0;
        } else {
            line[line_length++] = (char)value;
        }
    }
}

void link_poll(uint32_t now)
{
    current_time = now;
    if (awaiting_result && (uint32_t)(now - requested_at) >= 7000) {
        awaiting_result = 0;
        recognized_letter = 0;
        link_send_camera("STOP\n");
        link_show_result(0);
    }
}

