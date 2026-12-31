package org.earpulse.bench;
import java.util.Locale;

final class Report {
    static final int FTM=0x0d, MB_CTRL_RF=0x0d, EH_CTRL_RF=2;
    final int flags,rate,seq,score,interval,level,tissue,ambient;
    static final String SERVICE="9eb74cf0-40ae-44c0-8c19-f1a87e790911";
    static int u(byte a){return a&255;}
    static int word(byte[] a,int i){return u(a[i])|(u(a[i+1])<<8);}
    Report(byte[] a){
        if(a==null||a.length!=13||u(a[0])!=0xa1)throw new IllegalArgumentException("Bad frame");
        int s=0;
        for(byte x:a)s+=u(x);
        if((s&255)!=0) throw new IllegalArgumentException("Checksum");
        flags=u(a[1]);seq=word(a,2);rate=u(a[4]);score=u(a[5]);
        interval=word(a,6);level=word(a,8);tissue=u(a[10]);ambient=u(a[11]);
        if(flags==0 || flags>=128 || ((flags&1)!=0 && flags!=1) || (flags==1)!=(rate!=0)||score>100||rate>165||(rate!=0&&rate<40))
            throw new IllegalArgumentException("Bad data");
    }
    String state(){
        if(flags==1)return "Rate estimate available";
        if((flags&4)!=0)return "Light outside usable range";
        if((flags&8)!=0)return "Motion or ambient interference";
        if((flags&16)!=0)return "Clipped input";
        if((flags&2)!=0)return "Settling";
        if((flags&64)!=0)return "Signal interrupted";
        return "Waiting for consistent intervals";
    }
    String details(){
        return String.format(Locale.US,"Quality     %d / 100\nLast interval     %s\nTissue DC     %.2f V\nAmbient DC     %.2f V\nActivity     %d counts\nFrame     %d",
                score,interval==0?"—":interval+" ms",tissue*.01,ambient*.01,level,seq);
    }
    static byte[] frame(byte[] id,int code,int... arguments){
        if(id==null||id.length!=8||u(id[7])!=0xe0||u(id[6])!=2||u(id[5])!=0x50)
            throw new IllegalArgumentException("Expected an ST25DV04KC-IE tag");
        byte[] request=new byte[11+arguments.length];
        request[0]=0x22;request[1]=(byte)code;request[2]=2;
        System.arraycopy(id,0,request,3,8);
        for(int i=0;i<arguments.length;i++)request[11+i]=(byte)arguments[i];
        return request;
    }
}
