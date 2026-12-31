#include "transport.h"
/* Experimental 128-bit service data, no company identifier or allocated UUID needed.
   9eb74cf0-40ae-44c0-8c19-f1a87e790911. On air, UUID bytes are little endian. */
void make_adv(uint8_t p[ADV_BYTES],const uint8_t mac[6],const uint8_t data[EP_LEN]){
    static const uint8_t uuid[16]={0x11,9,0x79,0x7e,0xa8,0xf1,0x19,0x8c,0xc0,0x44,0xae,0x40,0xf0,0x4c,0xb7,0x9e};
    p[0]=0x42; // random static address, ADV_NONCONN_IND
    p[1]=37;
    for(int i=0;i<6;i++)p[i+2]=mac[i];
    p[7]|=0xc0;
    p[8]=30;p[9]=0x21;
    for(int i=0;i<16;i++)p[i+10]=uuid[i];
    for(int i=0;i<EP_LEN;i++)p[26+i]=data[i];
}
#define USER 0x53
#define SYS  0x57
static int reg_write(uint8_t slave,uint16_t address,uint8_t value){
    const uint8_t cmd[]={address>>8,address&255,value};
    return bus_write(slave,cmd,sizeof(cmd));
}
int send_mail(const uint8_t data[EP_LEN]){
    uint8_t status=0;
    if(!bus_read(USER,0x2006,&status,1))return -1;
    if(!(status&1)){
        if(!reg_write(USER,0x2006,1)||!bus_read(USER,0x2006,&status,1)||!(status&1))return -2;
    }
    if(status&6)return 0; // busy, never blindly overwrite unread data
    uint8_t buf[2+EP_LEN]={0x20,0x08};
    for(int i=0;i<EP_LEN;i++)buf[i+2]=data[i];
    if(!bus_write(USER,buf,sizeof buf))return -3;
    // ES0617 section 1.2.2. Issue immediate A6h write-address polls, each with STOP.
    for(int i=0;i<32;i++)if(bus_write(USER,0,0))return 1;
    return -4;
}
#ifdef FACTORY_FTM
// Separate opt-in fixture image, for a NEW tag at documented factory settings.
// Do not flash on a programmed device. No password or lock byte is changed.
int factory_enable_mailbox(void){
    uint8_t config=0;
    if(!bus_read(SYS,0x000d,&config,1))return -1;
    if(config&1)return 1;
    if(config!=0)return -2;
    const uint8_t present[19]={0x09,0,[10]=9};
    if(!bus_write(SYS,present,sizeof present))return -3;
    uint8_t open=0;
    if(!bus_read(USER,0x2004,&open,1)||!(open&1))return -4;
    if(!reg_write(SYS,0x000d,1))return -5;
    delay_us(20000);
    if(!bus_read(SYS,0x000d,&config,1)||config!=1)return -6;
    return 1;
}
#endif
