"""Minimal Samsung download-mode client over the vendor COM port (packet layouts from Heimdall 2.0.2)."""
import struct,sys,time,serial,serial.tools.list_ports as lp
class LokeError(RuntimeError): pass
class Loke:
    def __init__(s):
        p=[x.device for x in lp.comports() if '04E8' in x.hwid.upper() and '685D' in x.hwid.upper()]
        if len(p)!=1: raise LokeError(f'expected one download-mode port, got {p}')
        s.p=serial.Serial(p[0],115200,timeout=5,write_timeout=60); s.part=131072; s.maxseq=800
    def rd(s,n,t=5):
        s.p.timeout=t; b=s.p.read(n)
        if len(b)!=n: raise LokeError(f'short read {len(b)}/{n}: {b[:16].hex()}')
        return b
    def ctl(s,*w): s.p.write(struct.pack(f'<{len(w)}I',*w).ljust(1024,b'\0'))
    def rsp(s,kind,t=5):
        k,v=struct.unpack('<II',s.rd(8,t))
        if k!=kind: raise LokeError(f'expected reply {kind:#x}, got {k:#x} value {v:#x}')
        return v
    def handshake(s):
        s.p.reset_input_buffer(); s.p.write(b'ODIN'); s.p.timeout=3; r=s.p.read(4); print('handshake',r); return r==b'LOKE'
    def begin(s):
        s.ctl(0x64,0,4); v=s.rsp(0x64); print('session reply',hex(v))
        if v:
            s.ctl(0x64,5,1048576); r=s.rsp(0x64)
            if r: raise LokeError(f'packet size refused {r}')
            s.part,s.maxseq=1048576,30
    def pit(s):
        s.ctl(0x65,1); n=s.rsp(0x65)
        if not 28<n<65536: raise LokeError(f'bad PIT size {n}')
        b=b''
        for i in range((n+499)//500):
            s.ctl(0x65,2,i); b+=s.rd(min(500,n-len(b)))
        s.ctl(0x65,3); s.rsp(0x65); return b
def parse(b):
    m,c=struct.unpack_from('<II',b)
    if m!=0x12349876 or 28+132*c>len(b): raise LokeError('bad PIT')
    z=lambda x:x.split(b'\0')[0].decode('ascii','replace')
    o=[]
    for i in range(c):
        e=struct.unpack_from('<9I32s32s32s',b,28+132*i); o.append(dict(bin=e[0],dev=e[1],id=e[2],off=e[5],cnt=e[6],name=z(e[9]),file=z(e[10])))
    return o
