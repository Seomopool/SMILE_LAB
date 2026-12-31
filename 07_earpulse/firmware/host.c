/* Replay exactly the signal code linked into both nRF52 binaries. */
#include "snn.h"
#include <stddef.h>
void replay(const int16_t *adc,size_t n,int no_reference,uint8_t *out){
    ear_snn state;
    snn_reset(&state);
    state.inhibit=(uint8_t)no_reference;
    for(size_t j=0;j<n;j++){
        int spike=snn_step(&state,adc+4*j);
        out[14*j]=(uint8_t)spike;
        snn_packet(&state,(uint16_t)j,out+14*j+1);
    }
}
