"""Make the Exynos encoder's realtime-capacity check succeed: the A40 kernel rejects its trial format, encoding itself works."""
import os
import subprocess,sys
V='/root/a40port/out/vendor/lib64/'; O=os.environ['WORK']+'/flash/'
SYM='_ZN19ExynosVideoCodecEnc21checkRealTimeResourceEiii'
for n in ('libExynosC2H264Enc.so','libExynosC2HevcEnc.so'):
    p=V+n; b=bytearray(open(p,'rb').read())
    r=[l.split() for l in subprocess.run(['readelf','-sW','--dyn-syms',p],capture_output=True,text=True).stdout.splitlines() if SYM in l and 'UND' not in l]
    assert r,n; va=int(r[0][1],16)
    seg=[l.split() for l in subprocess.run(['readelf','-lW',p],capture_output=True,text=True).stdout.splitlines() if l.strip().startswith('LOAD')]
    off=next(va-int(s[2],16)+int(s[1],16) for s in seg if int(s[2],16)<=va<int(s[2],16)+int(s[4],16))
    print(n,hex(va),hex(off),b[off:off+8].hex())
    b[off:off+8]=bytes.fromhex('00008052c0035fd6')  # mov w0,#0 ; ret
    open(O+n,'wb').write(b); open(p,'r+b').write(b)
