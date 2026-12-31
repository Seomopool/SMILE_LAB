/* EarPulse bench firmware. nRF52832 QFAA, SWD, bare metal, no SoftDevice.
   M1 AIN4..7: tissue light, tissue PPG, ambient light, ambient PPG.
   P0.14 SDA, P0.15 SCL. M1 DCC unused. LX crystal 32768 Hz. */
#include "nrf.h"
#include "snn.h"
#include "transport.h"
#include <stdbool.h>
#if (defined(BUILD_NFC)+defined(BUILD_SOLAR)+defined(FACTORY_FTM)+defined(BUILD_CAPTURE))!=1
#error Select one profile
#endif
static volatile uint32_t ticks,advertise;
volatile int ep_status;
volatile uint32_t ep_adc_faults,ep_gaps;
volatile int16_t ep_last_adc[4];
volatile uint8_t ep_last_packet[EP_LEN];
#ifdef BUILD_CAPTURE
#define FRAMES (30*FS)
volatile int16_t ep_capture[FRAMES][4] __attribute__((aligned(4)));
volatile uint32_t ep_count;
#endif
static int16_t dma[4] __attribute__((aligned(4)));
static uint8_t radio_buf[ADV_BYTES] __attribute__((aligned(4)));
static ear_snn state;
static uint32_t rng;
static unsigned next_random(void){
    rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng;
}
void delay_us(unsigned us){
    uint32_t start=DWT->CYCCNT;
    while((DWT->CYCCNT-start)<64*us)__NOP();
}
static bool event(volatile uint32_t *address,unsigned us){
    uint32_t start=DWT->CYCCNT;
    while(!*address)if((DWT->CYCCNT-start)>64*us)return false;
    *address=0; (void)*address;return true;
}
static void fail(int code){
    ep_status=code;
    for(;;)__WFE();
}
#define SDA (1u<<14)
#define SCL (1u<<15)
static void low(uint32_t p){NRF_P0->OUTCLR=p;}
static void release(uint32_t p){NRF_P0->OUTSET=p;}
static int line_up(uint32_t p){
    release(p);
    uint32_t t=DWT->CYCCNT;
    while(!(NRF_P0->IN&p))if(DWT->CYCCNT-t>64000)return 0;
    return 1;
}
static void stop(void){
    low(SCL);low(SDA);delay_us(4);line_up(SCL);delay_us(5);release(SDA);delay_us(5);
}
static void bus_init(void){
    release(SDA|SCL);
    NRF_P0->PIN_CNF[14]=NRF_P0->PIN_CNF[15]=1u|(GPIO_PIN_CNF_DRIVE_S0D1<<GPIO_PIN_CNF_DRIVE_Pos);
    delay_us(10);
    for(int i=0;i<9 && !(NRF_P0->IN&SDA);i++){low(SCL);delay_us(6);line_up(SCL);delay_us(6);}
    stop();
}
static int start(void){
    release(SDA);delay_us(4);
    if(!line_up(SCL))return 0;
    delay_us(5);
    if(!(NRF_P0->IN&SDA))return 0;
    low(SDA);delay_us(5);low(SCL);return 1;
}
static int bit(int out){
    if(out)release(SDA);else low(SDA);
    delay_us(5);
    if(!line_up(SCL))return -1;
    delay_us(4);int v=!!(NRF_P0->IN&SDA);
    low(SCL);delay_us(1);return v;
}
static int put(uint8_t v){
    for(int i=7;i>=0;i--)if(bit(v&(1u<<i))<0)return 0;
    return bit(1)==0;
}
int bus_write(uint8_t slave,const uint8_t *data,unsigned length){
    int ok=start()&&put(slave<<1);
    for(unsigned i=0;ok&&i<length;i++)ok=put(data[i]);
    stop();return ok;
}
int bus_read(uint8_t slave,uint16_t address,uint8_t *data,unsigned length){
    int ok=start()&&put(slave<<1)&&put(address>>8)&&put(address&255)&&start()&&put((slave<<1)|1);
    for(unsigned i=0;ok&&i<length;i++){
        uint8_t v=0;
        for(int j=0;j<8;j++){
            int b=bit(1);if(b<0){ok=0;break;}v=(v<<1)|b;
        }
        data[i]=v; if(bit(i+1==length)<0)ok=0;
    }
    stop();return ok;
}
static void init_adc(void){
    NRF_SAADC->RESOLUTION=SAADC_RESOLUTION_VAL_12bit;
    for(unsigned i=0;i<4;i++){
        NRF_SAADC->CH[i].PSELP=SAADC_CH_PSELP_PSELP_AnalogInput4+i;
        NRF_SAADC->CH[i].PSELN=0;
        NRF_SAADC->CH[i].CONFIG=(SAADC_CH_CONFIG_GAIN_Gain1_4<<SAADC_CH_CONFIG_GAIN_Pos)|
            ((i%2?SAADC_CH_CONFIG_TACQ_40us:SAADC_CH_CONFIG_TACQ_10us)<<SAADC_CH_CONFIG_TACQ_Pos);
    }
    NRF_SAADC->ENABLE=1;
    NRF_SAADC->EVENTS_CALIBRATEDONE=0;NRF_SAADC->TASKS_CALIBRATEOFFSET=1;
    if(!event(&NRF_SAADC->EVENTS_CALIBRATEDONE,5000))fail(-10);
    // As in nrfx 3.9, latch a temporary buffer before STOP to collect any
    // post-calibration samples. Normal scans clear and reuse the buffer.
    NRF_SAADC->RESULT.PTR=(uint32_t)dma;
    NRF_SAADC->RESULT.MAXCNT=2;
    NRF_SAADC->EVENTS_STARTED=0;NRF_SAADC->TASKS_START=1;
    if(!event(&NRF_SAADC->EVENTS_STARTED,500))fail(-12);
    NRF_SAADC->EVENTS_STOPPED=0;NRF_SAADC->TASKS_STOP=1;
    if(!event(&NRF_SAADC->EVENTS_STOPPED,1500))fail(-11);
    NRF_SAADC->ENABLE=0;
}
static bool sample(void){
    NRF_SAADC->ENABLE=1;
    NRF_SAADC->RESULT.PTR=(uint32_t)dma;
    NRF_SAADC->RESULT.MAXCNT=4;
    NRF_SAADC->EVENTS_STARTED=0;NRF_SAADC->EVENTS_END=0;
    NRF_SAADC->TASKS_START=1;
    bool ok=event(&NRF_SAADC->EVENTS_STARTED,500);
    if(ok){
        NRF_SAADC->TASKS_SAMPLE=1;
        ok=event(&NRF_SAADC->EVENTS_END,1500)&&NRF_SAADC->RESULT.AMOUNT==4;
    }
    NRF_SAADC->EVENTS_STOPPED=0;NRF_SAADC->TASKS_STOP=1;
    bool stopped=event(&NRF_SAADC->EVENTS_STOPPED,500);
    NRF_SAADC->ENABLE=0;
    __DMB();return ok&&stopped;
}
static int transmit(uint8_t *packet){
    uint32_t id0=NRF_FICR->DEVICEADDR[0],id1=NRF_FICR->DEVICEADDR[1];
    uint8_t mac[]={id0,id0>>8,id0>>16,id0>>24,id1,id1>>8};
    make_adv(radio_buf,mac,packet);
    int ok=0;
    NRF_CLOCK->EVENTS_HFCLKSTARTED=0;
    NRF_CLOCK->TASKS_HFCLKSTART=1;
    if(!event(&NRF_CLOCK->EVENTS_HFCLKSTARTED,5000))goto done;
    NRF_RADIO->POWER=1;
    NRF_RADIO->MODE=RADIO_MODE_MODE_Ble_1Mbit;
    NRF_RADIO->TXPOWER=RADIO_TXPOWER_TXPOWER_Neg4dBm;
    NRF_RADIO->BASE0=0x89bed600;NRF_RADIO->PREFIX0=0x8e;
    NRF_RADIO->TXADDRESS=0;
    NRF_RADIO->PCNF0=(1u<<RADIO_PCNF0_S0LEN_Pos)|8u;
    NRF_RADIO->PCNF1=(1u<<RADIO_PCNF1_WHITEEN_Pos)|(3u<<RADIO_PCNF1_BALEN_Pos)|37u;
    NRF_RADIO->CRCCNF=3u|(1u<<RADIO_CRCCNF_SKIPADDR_Pos);
    NRF_RADIO->CRCINIT=0x555555;NRF_RADIO->CRCPOLY=0x100065b;
    NRF_RADIO->PACKETPTR=(uint32_t)radio_buf;
    NRF_RADIO->SHORTS=RADIO_SHORTS_READY_START_Msk|RADIO_SHORTS_END_DISABLE_Msk;
    static const uint8_t freq[]={2,26,80};
    for(unsigned i=0;i<3;i++){
        NRF_RADIO->FREQUENCY=freq[i];NRF_RADIO->DATAWHITEIV=37+i;
        NRF_RADIO->EVENTS_DISABLED=0;NRF_RADIO->TASKS_TXEN=1;
        if(!event(&NRF_RADIO->EVENTS_DISABLED,2500))goto done;
    }
    ok=1;
done:
    NRF_RADIO->POWER=0;NRF_CLOCK->TASKS_HFCLKSTOP=1;
    return ok;
}
void RTC1_IRQHandler(void){
    if(NRF_RTC1->EVENTS_COMPARE[0]){
        NRF_RTC1->EVENTS_COMPARE[0]=0;
        uint32_t n=NRF_RTC1->CC[0];
        do{n=(n+1024)&0xffffff;ticks++;}while((((n-NRF_RTC1->COUNTER)-3u)&0xffffff)>0x7fffff);
        NRF_RTC1->CC[0]=n;
    }
#ifdef BUILD_SOLAR
    if(NRF_RTC1->EVENTS_COMPARE[1]){
        NRF_RTC1->EVENTS_COMPARE[1]=0;
        NRF_RTC1->CC[1]=(NRF_RTC1->CC[1]+65536+(next_random()%328))&0xffffff;
        advertise=1;
    }
#endif
    __SEV();
}
static void clock_start(void){
    NRF_CLOCK->LFCLKSRC=CLOCK_LFCLKSRC_SRC_Xtal;
    NRF_CLOCK->EVENTS_LFCLKSTARTED=0;NRF_CLOCK->TASKS_LFCLKSTART=1;
    // Startup can be slow. Never leave the CPU in a sustained busy wait for LFCLK.
    NRF_CLOCK->INTENSET=CLOCK_INTENSET_LFCLKSTARTED_Msk;
    NVIC_ClearPendingIRQ(POWER_CLOCK_IRQn);NVIC_EnableIRQ(POWER_CLOCK_IRQn);
    while(!NRF_CLOCK->EVENTS_LFCLKSTARTED)__WFE();
    NRF_RTC1->PRESCALER=0;NRF_RTC1->TASKS_CLEAR=1;
    NRF_RTC1->CC[0]=1024;
    NRF_RTC1->INTENSET=RTC_INTENSET_COMPARE0_Msk;
#ifdef BUILD_SOLAR
    NRF_RTC1->CC[1]=65536+512;
    NRF_RTC1->INTENSET=RTC_INTENSET_COMPARE1_Msk;
#endif
    NVIC_EnableIRQ(RTC1_IRQn);NRF_RTC1->TASKS_START=1;
}
void POWER_CLOCK_IRQHandler(void){
    NRF_CLOCK->INTENCLR=CLOCK_INTENCLR_LFCLKSTARTED_Msk;__SEV();
}
int main(void){
    CoreDebug->DEMCR|=CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT=0;DWT->CTRL|=DWT_CTRL_CYCCNTENA_Msk;
    NRF_POWER->DCDCEN=0;
    if(!(DWT->CTRL & DWT_CTRL_CYCCNTENA_Msk))fail(-13);
    rng=NRF_FICR->DEVICEID[0]|1;
#ifdef FACTORY_FTM
    delay_us(5000);bus_init();
    fail(factory_enable_mailbox());
#endif
    snn_reset(&state);state.flags=WARM;clock_start();
    // Rest in LFCLK sleep while the reservoir recovers. Tag is ready by first send.
    while(ticks<4)__WFE();
#ifdef BUILD_NFC
    bus_init();
#endif
    init_adc();
    uint32_t prior=ticks;uint16_t seq=0;
    for(;;){
        if(prior==ticks&&!advertise){__WFE();continue;}
        uint32_t now=ticks;
        if(prior!=now){
            if(now-prior>1){
                ep_gaps++;snn_reset(&state);state.flags=GAP;
#ifdef BUILD_CAPTURE
                fail(-30);
#endif
            }
            prior=now;
            if(sample()){
                for(int i=0;i<4;i++)ep_last_adc[i]=dma[i];
                snn_step(&state,dma);
#ifdef BUILD_CAPTURE
                for(int i=0;i<4;i++)ep_capture[ep_count][i]=dma[i];
                if(++ep_count==FRAMES){
                    NRF_RTC1->TASKS_STOP=1;
                    fail(FRAMES); // terminal success, retain data in SRAM for SWD
                }
#endif
            }else{
                ep_adc_faults++;snn_reset(&state);state.flags=GAP;
#ifdef BUILD_CAPTURE
                fail(-31);
#endif
            }
        }
#ifdef BUILD_CAPTURE
        continue;
#elif defined(BUILD_NFC)
        if(now%FS)continue;
#else
        if(!advertise)continue;
        advertise=0;
#endif
        uint8_t packet[EP_LEN];snn_packet(&state,seq++,packet);
        for(int i=0;i<EP_LEN;i++)ep_last_packet[i]=packet[i];
#ifdef BUILD_NFC
        ep_status=send_mail(packet);
#else
        ep_status=transmit(packet);
#endif
    }
}
