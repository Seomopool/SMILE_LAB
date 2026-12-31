/* Host bench, not linked into the target. Compile with assertions enabled. */
#include "transport.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
static unsigned boot,opened,ctl,delays,attempts,write_count,tries,mode,sent;
static uint8_t last[EP_LEN];
void delay_us(unsigned us){delays+=us;}
int bus_read(uint8_t slave,uint16_t reg,uint8_t *d,unsigned n){
    assert(n==1);
    if(slave==0x57){assert(reg==13);*d=boot;return 1;}
    assert(slave==0x53);
    if(reg==0x2004){*d=opened;return 1;}
    assert(reg==0x2006);*d=ctl;return mode!=1;
}
int bus_write(uint8_t slave,const uint8_t *d,unsigned n){
    if(slave==0x57){
        assert(n==19||n==3);
        if(n==19){
            assert(d[0]==9&&d[10]==9);
            for(int i=1;i<19;i++)if(i!=10)assert(d[i]==0);
            attempts++;opened=1;return 1;
        }
        assert(opened&&d[0]==0&&d[1]==13&&d[2]==1);boot=1;write_count++;return 1;
    }
    assert(slave==0x53);
    if(n==0){tries++;return tries>=4&&mode!=4;}
    if(n==3){assert(d[0]==32&&d[1]==6&&d[2]==1);ctl=mode==2?0:1;return 1;}
    assert(n==15&&ctl==1&&d[0]==32&&d[1]==8);
    if(mode==3)return 0;
    memcpy(last,d+2,EP_LEN);sent++;ctl=3;return 1;
}
int main(int argc,char **argv){
    assert(argc==2);
    // Simulated new IC. No bus access outside this process.
    assert(factory_enable_mailbox()==1&&write_count==1&&attempts==1&&delays>=5000);
    assert(factory_enable_mailbox()==1&&write_count==1&&attempts==1);
    boot=2;assert(factory_enable_mailbox()==-2&&write_count==1&&attempts==1);
    ear_snn snn;snn_reset(&snn);
    for(int i=0;i<32*30;i++){
        int16_t in[]={2190,(int16_t)(1510+30*sin(i*2*3.14159265359*1.2/32)),2190,1510};
        snn_step(&snn,in);
    }
    uint8_t frame[EP_LEN],adv[ADV_BYTES],id[6]={1,2,3,4,5,6};
    snn_packet(&snn,0xb1e7,frame);
    assert(frame[1]==1&&frame[4]>=71&&frame[4]<=73);
    assert(send_mail(frame)==1&&sent==1&&tries==4&&!memcmp(frame,last,13));
    assert(send_mail(frame)==0&&sent==1);
    ctl=5;assert(send_mail(frame)==0&&sent==1);
    for(mode=1;mode<=4;mode++){
        ctl=tries=0;
        assert(send_mail(frame)==-(int)mode);
    }
    assert(tries==32);
    make_adv(adv,id,frame);
    assert(adv[0]==0x42&&adv[1]==37&&adv[7]==0xc6&&adv[8]==30&&adv[9]==0x21);
    assert(!memcmp(last,adv+26,13));
    FILE *f=fopen(argv[1],"wb");assert(f);
    assert(fwrite(adv,1,39,f)==39);assert(fwrite(last,1,13,f)==13);
    snn_reset(&snn);int16_t blank[4]={0};snn_step(&snn,blank);
    snn_packet(&snn,0xffff,frame);assert(!frame[4]);assert(fwrite(frame,1,13,f)==13);
    fclose(f);
    // Two simulated hours of bounded, untrusted ADC input with UBSan/ASan.
    unsigned x=17;
    for(int i=0;i<7200*32;i++){
        int16_t val[4];
        for(int j=0;j<4;j++){x=x*1664525u+1013904223u;val[j]=(int16_t)((int)(x>>19)-2048);}
        snn_step(&snn,val);snn_packet(&snn,i,frame);
        unsigned sum=0;for(unsigned j=0;j<13;j++)sum+=frame[j];
        assert((sum&255)==0&&((snn.flags==VALID)==(snn.bpm!=0)));
    }
    puts("C mock PASS. Factory idempotence, status, busy, four I/O failure paths, bounded polling, packet equivalence, 230400 ADC stress frames.");
}
