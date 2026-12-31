#ifndef EAR_SNN_H
#define EAR_SNN_H
#include <stdint.h>
enum { FS=32, EP_LEN=13, VALID=1, WARM=2, LIGHT_BAD=4, MOTION=8, CONTACT=16, UNSTABLE=32, GAP=64 };
typedef struct {
    int32_t avg[4], v[2], m, envelope, interference;
    uint32_t ticks,last;
    uint16_t rr[5], fault_hold;
    uint8_t count, armed, flags, bpm, quality, inhibit;
} ear_snn;
void snn_reset(ear_snn *s);
int snn_step(ear_snn *s,const int16_t adc[4]);
void snn_packet(const ear_snn *s,uint16_t seq,uint8_t out[EP_LEN]);
#endif
