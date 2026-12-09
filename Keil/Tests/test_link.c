#include "link.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static char sent[512];
static char displayed;
void link_send_camera(const char *text) { assert(strlen(sent)+strlen(text)<sizeof(sent)); strcat(sent,text); }
void link_show_result(char letter) { displayed=letter; }
static void task(unsigned id) { unsigned i; unsigned char frame[]={0xA5,0,0xFF,0xFF,0xFF}; frame[1]=(unsigned char)id; sent[0]=0; for(i=0;i<5;i++) link_hmi_byte(frame[i]); }
static void camera(const char *s) { while(*s) link_camera_byte((unsigned char)*s++); }
int main(void)
{
    unsigned i; char result[96]; unsigned long old;
    link_poll(100);
    for(i=0;i<=5;i++){task(i);assert(selected_task==i);}
    assert(task_events==6);
    link_hmi_byte(0xA5);link_hmi_byte(9);link_hmi_byte(0xFF);
    assert(task_events==6);
    link_hmi_byte(0xA5);link_hmi_byte(1);link_hmi_byte(0);
    task(2); assert(selected_task==2);
    assert(strstr(sent,"MODE,TOP\nREAD,")!=NULL);
    camera("READY,TOP,5\nMODEOK,TOP\nRESULT,0,A,90,1,1\n"); assert(displayed==0);
    sprintf(result,"RESULT,%lu,B,92,161,104\r\n",(unsigned long)request_id);
    camera(result);assert(displayed=='B');assert(result_events==1);
    task(2);old=request_id;task(2);
    sprintf(result,"RESULT,%lu,C,92,1,1\n",old);camera(result);assert(displayed==0);
    sprintf(result,"RESULT,%lu,F,92,1,1\n",(unsigned long)request_id);camera(result);assert(displayed==0);
    sprintf(result,"RESULT,%lu,AB,92,1,1\n",(unsigned long)request_id);camera(result);assert(displayed==0);
    for(i=0;i<120;i++) { link_camera_byte('X'); }
    link_camera_byte('\n');
    sprintf(result,"RESULT,%lu,E,92,1,1\n",(unsigned long)request_id);camera(result);assert(displayed=='E');
    task(2);task(0);camera(result);assert(displayed==0);assert(strcmp(sent,"STOP\n")==0);
    task(2);sprintf(result,"FAIL,%lu,TEMPLATES_MISSING\n",(unsigned long)request_id);camera(result);assert(displayed==0);
    task(2);link_poll(7100);assert(strcmp(sent+strlen(sent)-5,"STOP\n")==0);
    puts("PASS: task IDs, split/concatenated frames, invalid frames, resync, stale results, stop, overflow and timeout");
    return 0;
}

