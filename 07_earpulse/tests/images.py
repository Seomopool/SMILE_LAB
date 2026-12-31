"""Read each released HEX independently, compare its bytes with the ELF, then
run the exact Thumb image from reset through 30 s of mocked peripherals.
No connection to real hardware. This is a functional test, not a timing model.
"""
from pathlib import Path
import re,hashlib,struct,subprocess
from elftools.elf.elffile import ELFFile
import unicorn as u
from unicorn.arm_const import UC_CPU_ARM_CORTEX_M4,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_LR
import math
root=Path(__file__).resolve().parents[1]
rom=512*1024
ram=0x20000000
P=0x50000000
CLK=0x40000000
ADC=0x40007000
RTC=0x40011000
RAD=0x40001000
DWT=0xe0001000
def intel(src):
    upper=0;data={};end=None;entry=None
    for row in src.read_text().splitlines():
        assert row.startswith(':') and not end
        frame=bytes.fromhex(row[1:])
        assert sum(frame)%256==0 and len(frame)==frame[0]+5
        a=int.from_bytes(frame[1:3],'big');typ=frame[3];b=frame[4:-1]
        if typ==0:
            for i,q in enumerate(b):
                addr=upper+a+i
                assert 0<=addr<rom and addr not in data
                data[addr]=q
        elif typ==1:
            assert not b;end=True
        elif typ in (2,4):
            upper=int.from_bytes(b,'big')<<(4 if typ==2 else 16)
        elif typ in (3,5):
            entry=int.from_bytes(b,'big') if typ==5 else int.from_bytes(b[:2],'big')*16+int.from_bytes(b[2:],'big')
        else:raise ValueError(typ)
    assert end and min(data)==0
    return data,entry
def expected_sample(j):
    return struct.pack('<4h',2185,1510+round(28*math.sin(j*2*math.pi*1.2/32)),2185,1510)
def check(name,broken=None):
    stem=root/'firmware/build'/name
    image,entry=intel(stem.with_suffix('.hex'))
    with stem.with_suffix('.elf').open('rb') as f:
        elf=ELFFile(f);table=elf.get_section_by_name('.symtab')
        sy={s.name:s.entry.st_value for s in table.iter_symbols()}
        assert elf.header.e_machine=='EM_ARM' and elf.header.e_entry==entry
        expected={p.header.p_paddr+j:x for p in elf.iter_segments() if p.header.p_type=='PT_LOAD' for j,x in enumerate(p.data())}
        assert expected==image
    raw=bytes(image.get(i,255) for i in range(max(image)+1))
    stack,reset=struct.unpack('<II',raw[:8])
    assert stack==ram+65536 and reset==entry==sy['Reset_Handler'] and reset&1
    def vec(n):return struct.unpack_from('<I',raw,(16+n)*4)[0]
    assert vec(0)==sy['POWER_CLOCK_IRQHandler'] and vec(17)==sy['RTC1_IRQHandler']
    machine=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS)
    machine.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
    for base,size in [(0,rom),(ram,65536),(CLK,0x100000),(P,4096),(0xe0000000,0x100000),(0x10000000,0x2000),(0xf0000000,4096)]:
        machine.mem_map(base,size)
    machine.mem_write(0,raw);machine.mem_protect(0,rom,u.UC_PROT_READ|u.UC_PROT_EXEC)
    machine.mem_write(ram,b'\xa5'*65536)
    machine.mem_write(0x10001000,b'\xff'*4096)
    machine.reg_write(UC_ARM_REG_SP,stack)
    def get(p):return int.from_bytes(machine.mem_read(p,4),'little')
    def setr(p,value):machine.mem_write(p,(value&0xffffffff).to_bytes(4,'little'))
    def var(k):return get(sy[k])
    setr(0x100000a4,0x04030201);setr(0x100000a8,0x0605)
    setr(0x10000060,0x913)
    # MMIO fixtures. Events complete on task write. No analog or RF channel is synthesized.
    snap=[];mail=[];frames=[];samples=[];a_on=False
    adc_ok=False
    def task(m,access,ptr,size,val,_):
        nonlocal a_on,adc_ok
        if val!=1:return
        if ptr==CLK+8:
            assert get(CLK+0x518)==1;setr(CLK+0x104,1)
        if ptr==CLK:setr(CLK+0x100,1)
        if ptr==ADC+12:
            assert get(ADC+0x500)==1 and get(ADC+0x5f0)==2
            for ch in range(4):
                p=ADC+0x510+16*ch
                assert (get(p),get(p+4),get(p+8))==(5+ch,0,0x200+((5 if ch%2 else 2)<<16))
            adc_ok=True;setr(ADC+0x110,1)
        if ptr==ADC:
            assert adc_ok and get(ADC+0x500)==1
            a_on=True;setr(ADC+0x100,1)
        if ptr==ADC+4:
            assert a_on and get(ADC+0x630)==4
            b=get(ADC+0x62c);assert b==sy['dma'] and b%4==0
            sample=expected_sample(len(samples));samples.append(sample)
            m.mem_write(b,sample);setr(ADC+0x634,3 if broken=='short' and len(samples)==65 else 4)
            setr(ADC+0x104,1)
        if ptr==ADC+8:a_on=False;setr(ADC+0x114,1)
        if ptr==RAD:
            assert get(RAD+0xffc)==1 and get(RAD+0x510)==3 and get(RAD+0x50c)==0xfc
            assert get(RAD+0x51c)==0x89bed600 and get(RAD+0x524)==0x8e
            assert get(RAD+0x514)==0x108 and get(RAD+0x518)==0x2030025
            assert (get(RAD+0x534),get(RAD+0x538),get(RAD+0x53c))==(0x103,0x100065b,0x555555)
            ch=len(frames)%3
            assert get(RAD+0x508)==[2,26,80][ch] and get(RAD+0x554)==37+ch
            data=bytes(m.mem_read(get(RAD+0x504),39))
            assert data[:10]==bytes.fromhex('42 25 01 02 03 04 05 c6 1e 21')
            assert data[10:26]==bytes.fromhex('1109797ea8f1198cc044ae40f04cb79e')
            frames.append(data[26:]);setr(RAD+0x110,1)
    for base in [ADC,CLK,RAD]:machine.hook_add(u.UC_HOOK_MEM_WRITE,task,begin=base,end=base+15)
    def cycles(m,access,p,size,val,_):setr(p,get(p)+320)
    machine.hook_add(u.UC_HOOK_MEM_READ,cycles,begin=DWT+4,end=DWT+4)
    # GPIO-level I2C peer. Simulate only the registers used and immediate ACKs.
    sda=1<<14;scl=1<<15
    lines=sda|scl;setr(P+0x510,lines)
    active=False;cmd=[];pos=0;this_byte=0;address=0
    regs={(0x57,0x0d):0,(0x53,0x2006):0,(0x53,0x2004):0}
    if broken=='configured':regs[0x57,0xd]=1
    def commit(stop):
        nonlocal address
        if len(cmd)<3 or cmd[0]&1:return
        address=(cmd[1]<<8)|cmd[2]
        if len(cmd)==3:return
        assert stop,cmd
        payload=bytes(cmd[3:]);slave=cmd[0]>>1
        if (slave,address)==(0x57,0x900):
            assert name=='FACTORY_FTM' and payload==b'\x00'*8+b'\x09'+b'\x00'*8
            regs[0x53,0x2004]=1
        elif (slave,address)==(0x57,0xd):
            assert payload==b'\x01' and regs[0x53,0x2004]==1 and name=='FACTORY_FTM'
            regs[0x57,0xd]=1
        elif (slave,address)==(0x53,0x2006):
            assert payload==b'\x01' and name=='BUILD_NFC'
            regs[slave,address]=1
        elif (slave,address)==(0x53,0x2008):
            assert regs[0x53,0x2006]==1 and len(payload)==13
            mail.append(payload) # reader immediately consumes the pending report
        else:raise AssertionError(cmd)
    def pins(m,access,p,size,v,_):
        nonlocal active,cmd,pos,this_byte,lines
        assert get(P+0x700+14*4)==0x601 and get(P+0x700+15*4)==0x601 or (p==P+0x508 and v==lines)
        prev=lines
        if p==P+0x508:lines|=v
        if p==P+0x50c:lines&=~v
        levels=lines
        if (lines&scl) and (prev&scl) and ((prev^lines)&sda):
            if active:commit(bool(lines&sda))
            active=not bool(lines&sda)
            pos=0;cmd=[];this_byte=0
        elif active and lines&scl and not prev&scl:
            reading=bool(cmd and cmd[0]&1)
            if pos==8:
                if not reading:
                    levels&=~sda
                    cmd.append(this_byte)
                    if len(cmd)==1:assert cmd[0]>>1 in (0x53,0x57)
                else:assert lines&sda;active=False
                pos=0;this_byte=0
            else:
                if reading:
                    assert lines&sda
                    data=regs[cmd[0]>>1,address]
                    if not data&(128>>pos):levels&=~sda
                else:this_byte=this_byte*2+int(bool(lines&sda))
                pos+=1
        setr(P+0x510,levels)
    machine.hook_add(u.UC_HOOK_MEM_WRITE,pins,begin=P+0x508,end=P+0x50c)
    def halt(m,pc,size,_):
        snap.append(pc+2);m.emu_stop()
    asm=subprocess.check_output(['arm-none-eabi-objdump','-d',str(stem.with_suffix('.elf'))],text=True)
    for pc in re.findall(r'^\s*([0-9a-f]+):\s+bf20\s+wfe',asm,re.M):
        machine.hook_add(u.UC_HOOK_CODE,halt,begin=int(pc,16),end=int(pc,16))
    def resume(pc):
        n=len(snap)
        machine.emu_start(pc|1,rom-4,count=200000)
        assert len(snap)==n+1,(name,'no WFE',hex(machine.reg_read(UC_ARM_REG_PC)))
    def irq(n):
        state=machine.context_save()
        machine.reg_write(UC_ARM_REG_LR,rom-3)
        machine.emu_start(vec(n),rom-4,count=1000)
        assert machine.reg_read(UC_ARM_REG_PC)==rom-4
        machine.context_restore(state)
    def bad(m,access,a,size,v,_):print("Unmapped",hex(a),hex(m.reg_read(UC_ARM_REG_PC)),flush=True)
    machine.hook_add(u.UC_HOOK_MEM_INVALID,bad)
    resume(reset)
    if name=='FACTORY_FTM':
        assert regs[0x57,0xd]==1 and var('ep_status')==1
        assert regs[0x53,0x2004]==int(not broken)
        assert not mail and not samples
        return 'Mailbox static enable verified' if not broken else 'Configured device unchanged'
    assert get(RTC)==1 and get(RTC+0x540)==1024
    assert get(0xe000e100)&(1<<17) and get(CLK+0x578)==0
    irq(0)
    now=0
    while now<30*32768+4096:
        cc=[get(RTC+0x540)]
        if name=='BUILD_SOLAR':cc.append(get(RTC+0x544))
        now=min(cc)
        if broken=='gap' and len(samples)==65:now+=1024
        setr(RTC+0x504,now)
        for n,v in enumerate(cc):
            if v<=now:setr(RTC+0x140+n*4,1)
        irq(17);resume(snap[-1])
        assert min([get(RTC+0x540+i*4) for i in range(len(cc))])>now
        if broken and var('ep_status'):
            assert var('ep_status')==((-30 if broken=='gap' else -31)&0xffffffff)
            return 'Rejected capture after '+broken+' fault'
    assert len(samples)==960 and var('ep_gaps')==var('ep_adc_faults')==0
    if name=='BUILD_CAPTURE':
        assert var('ep_count')==960 and var('ep_status')==960
        assert bytes(machine.mem_read(sy['ep_capture'],7680))==b''.join(samples)
        assert not mail and not frames
        return '960 intact SRAM records, no RF'
    if name=='BUILD_SOLAR':
        assert not mail and len(frames) in (42,45),len(frames)
        assert frames[::3]==frames[1::3]==frames[2::3]
        reports=frames[::3]
    else:
        assert len(mail)==30 and not frames,(len(mail),var('ep_status'))
        reports=mail
    assert var('ep_status')==1
    for i,b in enumerate(reports):
        assert b[0]==0xa1 and sum(b)%256==0 and int.from_bytes(b[2:4],'little')==i
        if i>=len(reports)//2:
            assert b[1]==1 and 70<=b[4]<=74
    assert reports[0][4]==0 and reports[0][1]&2
    return f'{len(reports)} reports, first settling, final {reports[-1][4]} bpm, {len(frames)} BLE sends, {len(mail)} NFC writes'
if __name__=='__main__':
    assert __debug__
    for p,f in [('BUILD_CAPTURE',None),('BUILD_CAPTURE','short'),('BUILD_CAPTURE','gap'),('FACTORY_FTM',None),('FACTORY_FTM','configured'),('BUILD_NFC',None),('BUILD_SOLAR',None)]:
        print(p,check(p,f),flush=True)
    print('PASS. ARM reset and interrupt code with injected clock, GPIO/I2C, ADC and radio events. HEX matches ELF. No physical timing or RF test.')
