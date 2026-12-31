#pragma once
#include <stdint.h>
// STM32H747XI. Arduino mbed_giga 4.6.0, variants/GIGA/variant.cpp, D22 through D45.
// Packed bit 0 = OUT01, bit 23 = OUT24. Separately unit tested on the host.
static inline uint32_t pack24(uint32_t e,uint32_t g,uint32_t i,uint32_t j,uint32_t k){
#define NEBIT(port,n,bit) ((((port)>>(n))&1u)<<(bit))
  return NEBIT(j,12,0)|NEBIT(g,13,1)|NEBIT(g,12,2)|NEBIT(j,0,3)|
         NEBIT(j,14,4)|NEBIT(j,1,5)|NEBIT(j,15,6)|NEBIT(j,2,7)|
         NEBIT(k,3,8)|NEBIT(j,3,9)|NEBIT(k,4,10)|NEBIT(j,4,11)|
         NEBIT(k,5,12)|NEBIT(j,5,13)|NEBIT(k,6,14)|NEBIT(j,6,15)|
         NEBIT(j,7,16)|NEBIT(i,14,17)|NEBIT(e,6,18)|NEBIT(k,7,19)|
         NEBIT(i,15,20)|NEBIT(i,10,21)|NEBIT(g,10,22)|NEBIT(i,13,23);
#undef NEBIT
}
