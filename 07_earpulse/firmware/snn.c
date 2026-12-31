/* Fixed-point, causal signed-spike network. One call per 31.25 ms.
   Each pair of ON/OFF sensory neurons shares a signed membrane potential.
   The output LIF receives spike counts only. All state belongs to the caller. */
#include "snn.h"
static int hi(int a,int b){return a>b?a:b;}
static int lo(int a,int b){return a<b?a:b;}
static int mag(int a){return a<0?-a:a;}
static int clamp(int x,int a,int b){return lo(hi(x,a),b);}
static int mean_step(int q,int x,int n){return q+(x*256-q)/n;}
void snn_reset(ear_snn *s){*s=(ear_snn){0};}
static int encode(int32_t *v,int sample){
    // Soft reset, signed population count. Beyond ±192 codes the drive clips.
    *v=(*v*7)/8+clamp(sample,-192,192);
    int count=*v/4;
    *v-=count*4;
    return count;
}
static void window(const ear_snn *s,int *rate,int *spread){
    int a[5]={0};int n=s->count;
    for(int i=0;i<n;i++){
        int j=i;
        for(;j && a[j-1]>s->rr[i];j--)a[j]=a[j-1];
        a[j]=s->rr[i];
    }
    *rate=0; *spread=100;
    if(n<3)return;
    int med=a[n/2],sum=0,k=0;
    for(int i=0;i<n;i++)if(mag(a[i]-med)*100<=20*med){sum+=a[i];++k;}
    if(!sum||k<3||k<n-1)return;
    *spread=100*(a[n-1]-a[0])/med;
    *rate=(60*FS*k+sum/2)/sum;
}
int snn_step(ear_snn *s,const int16_t adc[4]){
    // AIN4/5 = tissue DC/PPG, AIN6/7 = attenuated reference DC/PPG.
    ++s->ticks;
    for(int i=0;i<4;i++){
        int val=clamp(adc[i],0,4095);
        s->avg[i]=s->ticks==1?val*256:mean_step(s->avg[i],val,i%2?24:48);
    }
    int lt=(s->avg[0]-s->avg[1])/256,lr=(s->avg[2]-s->avg[3])/256;
    int qt=adc[1]-s->avg[1]/256,qr=adc[3]-s->avg[3]/256;
    int ratio=clamp(256*lt/hi(1,lr),64,1024);
    int a=encode(&s->v[0],qt),b=encode(&s->v[1],qr);
    // An excitatory tissue spike has weight 256. The ambient synapse is inhibitory.
    int inh=s->inhibit?0:b*ratio;
    int drive=a*256-inh;
    s->m=s->m*3/4+drive;
    s->envelope=mean_step(s->envelope,mag(drive)/64,32);
    s->interference=mean_step(s->interference,mag(inh)/64,16);
    int env=s->envelope/256,ambient=s->interference/256;
    int flags=(s->ticks<=6*FS)?WARM:0;
    if(lt<135||lr<135||lt>1870||lr>1870||lt>lr*4||lr>lt*4||
       adc[0]>3530||adc[2]>3530) flags|=LIGHT_BAD;
    if(mag(qt)>360||mag(qr)>360||env>184||ambient>hi(8,env*2))flags|=MOTION;
    if(adc[1]<190||adc[1]>3480||adc[3]<190||adc[3]>3480)flags|=CONTACT;
    if(flags&(MOTION|LIGHT_BAD|CONTACT))s->fault_hold=2*FS;
    else if(s->fault_hold){s->fault_hold--;flags|=GAP;}
    if(flags){
        s->last=0;s->count=0;s->armed=0;
        s->bpm=0;s->quality=0;s->flags=flags;
        return 0;
    }
    // Hysteretic rearming needs a negative phase. Refractory period = 343.75 ms.
    int threshold=hi(6,env)*128;
    if(s->m< -threshold)s->armed=1;
    if(s->last && s->ticks-s->last>52){s->count=0;s->last=0;}
    int spike=0;
    if(s->m>=threshold && s->armed && (!s->last||s->ticks-s->last>=11)){
        uint32_t delta=s->ticks-s->last;
        if(s->last && delta<=52){
            for(int i=4;i>0;i--)s->rr[i]=s->rr[i-1];
            s->rr[0]=(uint16_t)delta;
            if(s->count<5)++s->count;
        }
        s->m=0;s->armed=0;s->last=s->ticks;spike=1;
    }
    int bpm,spread;
    window(s,&bpm,&spread);
    s->quality=(uint8_t)clamp(100-spread-ambient*12/hi(1,env)-hi(0,10-env)*5,0,100);
    if(bpm<40||bpm>165||env<5||s->quality<46||s->ticks-s->last>51){
        s->flags=UNSTABLE;s->bpm=0;
    }else{s->flags=VALID;s->bpm=(uint8_t)bpm;}
    return spike;
}
static void le16(uint8_t *p,int x){p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);}
void snn_packet(const ear_snn *s,uint16_t seq,uint8_t out[EP_LEN]){
    out[0]=0xA1;out[1]=s->flags;le16(out+2,seq);
    out[4]=s->bpm;out[5]=s->quality;
    le16(out+6,s->count?(s->rr[0]*1000+16)/32:0);
    le16(out+8,s->envelope/256);
    for(int i=0;i<2;i++)out[10+i]=(uint8_t)(s->avg[i*2]/256*240/4096);
    uint8_t sum=0;
    for(int i=0;i<12;i++)sum+=out[i];
    out[12]=(uint8_t)(0-sum);
}
