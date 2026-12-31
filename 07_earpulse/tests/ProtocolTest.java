package org.earpulse.bench;
import java.util.*;
import java.nio.file.*;
import java.nio.ByteBuffer;
final class ProtocolTest {
    static void require(boolean a){if(!a)throw new AssertionError();}
    static void reject(byte[] d){
        try{new Report(d);throw new AssertionError();}catch(IllegalArgumentException expected){}
    }
    public static void main(String[] args)throws Exception{
        byte[] buf=Files.readAllBytes(Paths.get(args[0]));require(buf.length==65);
        byte[] ble=Arrays.copyOfRange(buf,26,39),mail=Arrays.copyOfRange(buf,39,52);
        require(Arrays.equals(ble,mail));
        byte[] uuid=new byte[16];for(int k=0;k<16;k++)uuid[k]=buf[25-k];
        ByteBuffer bytes=ByteBuffer.wrap(uuid);
        require(new UUID(bytes.getLong(),bytes.getLong()).equals(UUID.fromString(Report.SERVICE)));
        Report r=new Report(mail);
        require(r.seq==0xb1e7&&r.flags==1&&r.rate==72&&r.interval>800&&r.interval<850);
        require(r.tissue==128&&r.ambient==128);
        Report blank=new Report(Arrays.copyOfRange(buf,52,65));
        require(blank.seq==65535&&blank.rate==0&&blank.flags!=1);
        for(int bit=0;bit<104;bit++){
            byte[] broken=mail.clone();broken[bit/8]^=1<<(bit%8);reject(broken);
        }
        reject(null);reject(new byte[12]);reject(new byte[14]);
        byte[] uid={1,2,3,4,5,0x50,2,(byte)0xe0};
        byte[] dyn=Report.frame(uid,0xad,Report.MB_CTRL_RF);
        require(Arrays.equals(dyn,new byte[]{34,(byte)0xad,2,1,2,3,4,5,0x50,2,(byte)0xe0,13}));
        require(Report.frame(uid,0xa0,Report.FTM)[11]==13);
        require(Arrays.equals(Report.frame(uid,0xae,Report.EH_CTRL_RF,1),new byte[]{34,(byte)0xae,2,1,2,3,4,5,0x50,2,(byte)0xe0,2,1}));
        byte[] read=Report.frame(uid,0xac,0,0);require(read.length==13&&read[11]==0&&read[12]==0);
        uid[5]++;try{Report.frame(uid,0xae,2,1);throw new AssertionError();}catch(IllegalArgumentException expected){}
        System.out.println("Java PASS. Received "+r.rate+" bpm, matching service UUID, signed byte fields, invalid state, 104 bit flips, UID and NFC-V commands.");
    }
}
