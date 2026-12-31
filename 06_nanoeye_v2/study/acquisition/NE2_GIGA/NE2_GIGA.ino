// NanoEye V2. GIGA R1 M7, D22..45 through READ24 only. Bench instrument.
// No radio, supply control or USB writes during acquisition. All measurement pins are inputs.
// Commands 1=100 ms, 2=250 ms, 5=500 ms. Each request is a separate burst.
#include <Arduino.h>
#include "map24.h"
struct Edge {uint32_t us, level;};
static constexpr uint32_t CAP=12288;
static Edge records[CAP];
static inline uint32_t readBus(){
  // Snapshot five ports. These are sequential loads, not a hardware latch.
  uint32_t e=GPIOE->IDR, g=GPIOG->IDR, i=GPIOI->IDR, j=GPIOJ->IDR, k=GPIOK->IDR;
  return pack24(e,g,i,j,k);
}
static void burst(uint32_t duration){
  uint32_t count=0,dropped=0,polls=0,maxgap=0;
  uint32_t initial=readBus(),last=initial,t0=micros(),previous=0;
  for(;;){
    uint32_t level=readBus();
    uint32_t t=micros()-t0;
    if(t-previous>maxgap)maxgap=t-previous;
    previous=t;
    if(t>=duration)break;
    ++polls;
    if(level!=last){
      if(count<CAP)records[count++]={t,level};
      else ++dropped;
      last=level;
    }
  }
  Serial.print("NE2,");Serial.print(duration);Serial.print(',');Serial.print(initial,HEX);
  Serial.print(',');Serial.print(count);Serial.print(',');Serial.print(polls);
  Serial.print(',');Serial.print(maxgap);Serial.print(',');Serial.println(dropped);
  for(uint32_t q=0;q<count;++q){
    Serial.print(records[q].us);Serial.print(',');Serial.println(records[q].level,HEX);
  }
  Serial.println("END");
}
void setup(){
  for(int p=22;p<=45;++p)pinMode(p,INPUT);
  Serial.begin(115200);
}
void loop(){
  if(!Serial.available()){delay(1);return;}
  int x=Serial.read();
  if(x=='1')burst(100000);
  if(x=='2')burst(250000);
  if(x=='5')burst(500000);
}
