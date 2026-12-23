import struct,tarfile,io,sys
d=sys.argv[1]
h=struct.pack(">4sIIQQI10QQII48s80s",b"AVB0",1,0,0,0,0,*[0]*10,0,3,0,b"avbtool 1.1.0",b"")
assert len(h)==256 and struct.unpack(">I",h[120:124])[0]==3
open(d+"/vbmeta.img","wb").write(h.ljust(4096,b"\0"))
r=tarfile.open(d+"/twrp-3.7.0_9-0-a40.img.tar").extractfile("recovery.img").read()
assert r[:8]==b"ANDROID!" and len(r)<=54272*1024
open(d+"/recovery.img","wb").write(r)
with tarfile.open(d+"/AP_TWRP_A40.tar","w",format=tarfile.USTAR_FORMAT) as t:
    for n in("recovery.img","vbmeta.img"): t.add(d+"/"+n,n)
print(tarfile.open(d+"/AP_TWRP_A40.tar").getnames(),"recovery",len(r))
