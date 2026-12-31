package org.earpulse.bench;
import android.app.Activity;
import android.Manifest;
import android.os.*;
import android.content.pm.PackageManager;
import android.bluetooth.*;
import android.bluetooth.le.*;
import android.nfc.*;
import android.nfc.tech.NfcV;
import android.view.*;
import android.widget.*;
import java.io.IOException;
import java.util.Arrays;

/** Foreground-only lab receiver. No writes to EEPROM, storage or network access. */
public final class Bench extends Activity {
    private TextView status,bpm,detail;
    private NfcAdapter nfc;
    private BluetoothLeScanner ble;
    private ScanCallback scan;
    private final Handler handler=new Handler(Looper.getMainLooper());
    private volatile int session=0;
    private int last=-1;
    private String selected;
    private final Runnable expired=()->clear("No fresh frame");
    private static final ParcelUuid SERVICE=ParcelUuid.fromString(Report.SERVICE);
    private TextView text(LinearLayout p,String s,int sz,int col){
        TextView v=new TextView(this);
        v.setText(s);v.setTextSize(sz);v.setTextColor(col);
        v.setPadding(0,12,0,12);v.setLineSpacing(3,1.2f);p.addView(v);return v;
    }
    private void button(LinearLayout p,String s,Runnable r){
        Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setOnClickListener(v->r.run());p.addView(b);
    }
    @Override public void onCreate(Bundle bundle){
        super.onCreate(bundle);
        nfc=NfcAdapter.getDefaultAdapter(this);
        ScrollView view=new ScrollView(this);
        LinearLayout p=new LinearLayout(this);p.setOrientation(LinearLayout.VERTICAL);
        p.setPadding(48,55,48,85);view.addView(p);setContentView(view);
        int dark=0xff163447,teal=0xff00685d;
        text(p,"EARPULSE    /    BENCH",18,dark);
        text(p,"Research prototype. Use one test tag at a time. BLE reports are public.",15,0xff963d1b);
        bpm=text(p,"— bpm",46,teal);status=text(p,"Choose a power source",18,dark);
        detail=text(p,"",16,dark);
        button(p,"NFC   ·   Power and read this prototype",this::startNfc);
        button(p,"Solar   ·   Listen for BLE",this::startBle);
        button(p,"Stop and clear",this::stop);
        text(p,"NFC needs a continuous field. Allow at least 15 seconds for charging and signal settling. Keep the coil aligned.",14,dark);
    }
    private void clear(String s){
        status.setText(s);bpm.setText("— bpm");detail.setText("");
    }
    private void stop(){
        session++;
        handler.removeCallbacks(expired);
        if(nfc!=null)try{nfc.disableReaderMode(this);}catch(Exception ignored){}
        if(ble!=null&&scan!=null)try{ble.stopScan(scan);}catch(Exception ignored){}
        scan=null;ble=null;selected=null;last=-1;clear("Stopped");
    }
    @Override public void onPause(){stop();super.onPause();}
    private void publish(int token,String mode,Report data){
        runOnUiThread(()->{
            if(token!=session||data.seq==last)return;
            last=data.seq;handler.removeCallbacks(expired);
            status.setText(mode+"   ·   "+data.state());
            bpm.setText((data.flags==1?Integer.toString(data.rate):"—")+" bpm");
            detail.setText(data.details());
            handler.postDelayed(expired,5500);
        });
    }
    private byte[] send(NfcV v,int cmd,int...args)throws IOException{
        byte[] resp=v.transceive(Report.frame(v.getTag().getId(),cmd,args));
        if(resp==null||resp.length==0||(resp[0]&1)!=0)throw new IOException("Command rejected");
        return Arrays.copyOfRange(resp,1,resp.length);
    }
    private void nfcLoop(int token,Tag t){
        try(NfcV v=NfcV.get(t)){
            if(v==null||token!=session)return;
            v.connect();
            byte[] cfg=send(v,0xa0,Report.FTM);
            if(cfg.length!=1||(cfg[0]&1)==0)throw new IllegalArgumentException("Enable the mailbox with the fixture first");
            if(token!=session)return;
            send(v,0xae,Report.EH_CTRL_RF,1); // only the volatile EH_EN bit
            runOnUiThread(()->{if(token==session)clear("Charging and waiting for the tag");});
            int tries=0,received=0;
            while(token==session){
                Thread.sleep(300);
                if(token!=session)return;
                try{
                    byte[] ctrl=send(v,0xad,Report.MB_CTRL_RF);
                    if(ctrl.length==1 && (ctrl[0]&3)==3){
                        byte[] data=send(v,0xac,0,0); // last byte read releases mailbox
                        publish(token,"NFC",new Report(data));received++;
                    }
                    if(received==0&&++tries==60)runOnUiThread(()->{
                        if(token==session)clear("No report yet. Check coil tuning and supply.");
                    });
                }catch(TagLostException e){throw e;}
                catch(IOException e){if(!v.isConnected())throw e;}
            }
        }catch(Exception failure){
            runOnUiThread(()->{
                if(token!=session)return;
                handler.removeCallbacks(expired);last=-1;
                clear(failure instanceof IllegalArgumentException?failure.getMessage():"Field lost. Remove and realign the tag.");
            });
        }
    }
    private void startNfc(){
        stop();
        if(nfc==null||!nfc.isEnabled()){clear("NFC unavailable or disabled");return;}
        final int token=session;
        clear("Hold the reader over the Loop board");
        Bundle opts=new Bundle();opts.putInt(NfcAdapter.EXTRA_READER_PRESENCE_CHECK_DELAY,1500);
        nfc.enableReaderMode(this,t->nfcLoop(token,t),NfcAdapter.FLAG_READER_NFC_V|NfcAdapter.FLAG_READER_SKIP_NDEF_CHECK,opts);
    }
    private void startBle(){
        stop();
        if(checkSelfPermission(Manifest.permission.BLUETOOTH_SCAN)!=PackageManager.PERMISSION_GRANTED||
           checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT)!=PackageManager.PERMISSION_GRANTED){
            requestPermissions(new String[]{Manifest.permission.BLUETOOTH_SCAN,Manifest.permission.BLUETOOTH_CONNECT},11);
            clear("After granting permission, tap Solar again.");return;
        }
        BluetoothManager m=getSystemService(BluetoothManager.class);
        BluetoothAdapter a=m==null?null:m.getAdapter();
        ble=a==null?null:a.getBluetoothLeScanner();
        if(ble==null){clear("Bluetooth unavailable or disabled");return;}
        final int token=session;
        clear("Listening for an EarPulse beacon");
        scan=new ScanCallback(){
            @Override public void onScanResult(int type,ScanResult result){
                if(token!=session||result.getScanRecord()==null)return;
                byte[] data=result.getScanRecord().getServiceData(SERVICE);
                if(data==null)return;
                try{
                    Report r=new Report(data);
                    String address=result.getDevice().getAddress();
                    if(selected==null)selected=address;
                    if(selected.equals(address))publish(token,"BLE",r);
                }catch(IllegalArgumentException ignored){}
            }
            @Override public void onScanFailed(int error){
                if(token==session)clear("Scan error "+error);
            }
        };
        ble.startScan(null,new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build(),scan);
    }
}
