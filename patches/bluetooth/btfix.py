"""service-bluetooth.jar: ask for ISehBluetooth with getService (returns null at once) instead of waitForService,
which waits forever on the A40 and ties up every system_server binder thread. The caller already handles null.
Also drop the BluetoothDump.BtLog calls: that debug log creates a BluetoothAdapter on the Bluetooth thread, and the
adapter registers itself through a blocking call back to the same thread."""
import os
import zipfile,struct,hashlib,zlib
P='/root/a40port/bt/service-bluetooth.jar'; O=os.environ['WORK']+'/flash/service-bluetooth.jar'
z=zipfile.ZipFile(P); i=z.getinfo('classes.dex'); assert i.compress_type==0
b=bytearray(open(P,'rb').read()); nl,el=struct.unpack_from('<HH',b,i.header_offset+26); s=i.header_offset+30+nl+el
d=bytearray(b[s:s+i.file_size]); assert d[:4]==b'dex\n' and struct.unpack_from('<BBH',d,0x203ac)==(0x71,0x10,291)
struct.pack_into('<H',d,0x203ae,290)
u=lambda o:struct.unpack_from('<I',d,o)[0]
def name(i):
    o=u(u(60)+4*i)
    while d[o]&0x80: o+=1
    return bytes(d[o+1:d.index(0,o+1)])
ids=[m for m in range(u(88)) for c,p,n in [struct.unpack_from('<HHI',d,u(92)+8*m)] if name(u(u(68)+4*c))==b'Landroid/bluetooth/BluetoothDump;' and name(n)==b'BtLog']
assert len(ids)==1,ids
sites=[o for o in range(0,len(d)-6,2) if d[o]==0x71 and d[o+1]==0x10 and struct.unpack_from('<H',d,o+2)[0]==ids[0] and d[o+5]==0]
ranged=[o for o in range(0,len(d)-6,2) if d[o]==0x77 and d[o+1]==1 and struct.unpack_from('<H',d,o+2)[0]==ids[0]]
for o in sites+ranged: d[o:o+6]=bytes(6)  # nop nop nop
print('BtLog calls removed',len(sites),'+',len(ranged))
d[12:32]=hashlib.sha1(d[32:]).digest(); struct.pack_into('<I',d,8,zlib.adler32(bytes(d[12:])))
b[s:s+len(d)]=d; crc=struct.pack('<I',zlib.crc32(bytes(d)))
if struct.unpack_from('<I',b,i.header_offset+14)[0]: b[i.header_offset+14:i.header_offset+18]=crc
old=struct.pack('<I',i.CRC); c=b.index(b'PK\x01\x02',s+len(d))
while b[c+46:c+46+struct.unpack_from('<H',b,c+28)[0]]!=b'classes.dex': c=b.index(b'PK\x01\x02',c+4)
assert b[c+16:c+20]==old; b[c+16:c+20]=crc
open(O,'wb').write(b); print('test',zipfile.ZipFile(O).testzip(),len(b))
