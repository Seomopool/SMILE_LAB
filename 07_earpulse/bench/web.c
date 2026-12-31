/* Exact EarPulse firmware/snn.c detector, called by the local optical test bench. */
#include "snn.h"
static ear_snn model;
static uint8_t packet[EP_LEN];
void ep_reset(int mute){snn_reset(&model);model.inhibit=(mute!=0);}
unsigned ep_feed(int a,int b,int c,int d){
    int16_t x[4]={a,b,c,d};
    int event=snn_step(&model,x);
    return ((unsigned)model.quality<<24)|((unsigned)model.bpm<<16)|((unsigned)model.flags<<8)|event;
}
unsigned ep_packet(int index){
    if(index==0)snn_packet(&model,(uint16_t)(model.ticks/FS),packet);
    return (unsigned)index<EP_LEN?packet[index]:0;
}
int ep_membrane(void){return model.m;}
